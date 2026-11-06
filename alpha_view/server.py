"""Read-only loopback HTTP API and buildless local assets."""
from __future__ import annotations

from collections import OrderedDict
import datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from urllib.parse import parse_qs, unquote, urlsplit

from .metrics import enrich_series, metric_specs, summarize
from .benchmarks import with_ruonia
from .store import Store, TERMINAL, encode
from . import explorer

STATIC = Path(__file__).resolve().parent / "static"
SERIES = [
    {"key": "equity", "label": "Стоимость портфеля", "unit": "money"},
    {"key": "pnl", "label": "Чистый PnL", "unit": "money"},
    {"key": "total_return", "label": "Доходность", "unit": "percent"},
    {"key": "drawdown", "label": "Просадка", "unit": "percent"},
    {"key": "turnover_cash", "label": "Оборот за бар", "unit": "money"},
    {"key": "pnl_per_turnover_bps", "label": "PnL / оборот", "unit": "bps"},
]


def downsample(rows, limit):
    """Preserve endpoints and bucket extrema for all numeric chart fields."""
    if len(rows) <= limit:
        return rows
    keys = sorted({key for row in rows for key, value in row.items()
                   if key != "time" and isinstance(value, (int, float))})
    # Prefer core plots if the requested budget cannot hold every custom field.
    priority = ["equity", "drawdown", "turnover_cash", "pnl_per_turnover_bps"]
    keys = [k for k in priority if k in keys] + [k for k in keys if k not in priority]
    keys = keys[:max(1, (limit - 2) // 2)]
    buckets = max(1, (limit - 2) // (2 * len(keys)))
    indices = {0, len(rows) - 1}
    for i in range(buckets):
        start = 1 + (len(rows) - 2) * i // buckets
        stop = 1 + (len(rows) - 2) * (i + 1) // buckets
        window = range(start, stop)
        if start < stop:
            for key in keys:
                valid = [j for j in window if isinstance(rows[j].get(key), (int, float))]
                if valid:
                    indices.add(min(valid, key=lambda j: rows[j][key]))
                    indices.add(max(valid, key=lambda j: rows[j][key]))
    return [rows[i] for i in sorted(indices)]


class API:
    def __init__(self, root):
        self.store = Store(root)
        self.cache = OrderedDict()
        self.series_cache = OrderedDict()
        self.lock = threading.RLock()

    @staticmethod
    def health(run):
        run = dict(run)
        stamp = dt.datetime.fromisoformat(run["heartbeat_at"].replace("Z", "+00:00"))
        run["stale"] = run["status"] not in TERMINAL and (dt.datetime.now(dt.timezone.utc) - stamp).total_seconds() > 15
        return run

    def entity(self, run, meta, with_series=False):
        key = (run["id"], meta["id"], meta["revision"])
        with self.lock:
            if key in self.cache and (not with_series or key in self.series_cache):
                self.cache.move_to_end(key)
                if with_series:
                    self.series_cache.move_to_end(key)
                return self.cache[key], self.series_cache.get(key, [])
            if not with_series and run['status'] in {'completed', 'succeeded'}:
                summary = explorer.saved_summary(run['config'], meta['id'], [m['key'] for m in metric_specs()])
                if summary is not None:
                    entity = dict(meta, metrics=summary)
                    self.cache[key] = entity
                    while len(self.cache) > 2048: self.cache.popitem(last=False)
                    return entity, []
            entity, rows = self.store.snapshot(run["id"], meta["id"])
            config = run["config"]
            key = (run["id"], entity["id"], entity["revision"])
            if key in self.cache:
                entity = self.cache[key]
            else:
                entity["metrics"] = summarize(rows, initial_capital=config["initial_capital"], periods_per_year=config["periods_per_year"])
            # Keep small summary records for comparisons, full arrays only for
            # charts actually opened. Never retain an entire research archive.
            for cache in (self.cache, self.series_cache):
                for old in list(cache):
                    if old[:2] == key[:2] and old != key:
                        cache.pop(old)
            self.cache[key] = entity
            while len(self.cache) > 2048:
                self.cache.popitem(last=False)
            series = []
            if with_series:
                series = enrich_series(rows, initial_capital=config["initial_capital"])
                self.series_cache[key] = series
                while len(self.series_cache) > 1 and (len(self.series_cache) > 16 or sum(map(len, self.series_cache.values())) > 50000):
                    self.series_cache.popitem(last=False)
            return entity, series

    def route(self, path, query):
        parts = [unquote(p) for p in path.strip("/").split("/")]
        if parts == ["api", "runs"]:
            return {"runs": [self.health(r) for r in self.store.list_runs()]}
        if len(parts) >= 3 and parts[:2] == ["api", "runs"]:
            run = self.health(self.store.get_run(parts[2]))
            metas = self.store.entities(run["id"])
            if len(parts) == 3:
                entities = [self.entity(run, meta)[0] for meta in metas]
                return {"run": run, "entities": entities, "metric_definitions": metric_specs(), "events": self.store.events(run["id"], 30)}
            if len(parts) == 5 and parts[3] == "entities":
                holdings_only = parts[4].endswith('.holdings')
                if holdings_only: parts[4] = parts[4][:-9]
                meta = next((m for m in metas if m["id"] == parts[4]), None)
                if meta is None:
                    if not run['config'].get('explorer'):
                        raise KeyError("Unknown entity")
                    result = explorer.derived(self.store, run, parts[4])
                    if result is None:
                        return {'pending': True, 'entity': {'id': parts[4], 'label': 'Пул выбранных альф', 'kind': 'pool'},
                                'series': [], 'total_points': 0, 'message': 'Исполняем объединённые позиции на полной истории…'}
                    entity, rows = result
                    capital = entity.get('metadata', {}).get('initial_capital', run['config']['initial_capital'])
                    entity = dict(entity, metrics=summarize(rows, initial_capital=capital,
                                                           periods_per_year=run['config']['periods_per_year']))
                    series = enrich_series(rows, initial_capital=capital)
                else:
                    entity, series = self.entity(run, meta, with_series=True)
                if holdings_only:
                    return {'entity': entity, 'series': [], 'holdings': explorer.holdings(run['config'], entity)}
                try:
                    limit = max(20, min(10000, int(query.get("max_points", ["1200"])[0])))
                except ValueError as exc:
                    raise ValueError("max_points must be an integer") from exc
                definitions = list(SERIES)
                described = {d["key"] for d in definitions}
                custom = entity.get("metadata", {}).get("series", [])
                for definition in custom:
                    if isinstance(definition, dict) and definition.get("key") not in described and all(k in definition for k in ("key", "label", "unit")):
                        definitions.append(definition)
                        described.add(definition["key"])
                view_config = dict(run['config'], initial_capital=entity.get('metadata', {}).get('initial_capital', run['config']['initial_capital']))
                series, ruonia = with_ruonia(series, view_config, self.store.root)
                return {"entity": entity, "series": downsample(series, limit), "total_points": len(series),
                        "sampled": len(series) > limit, "series_definitions": definitions,
                        "benchmarks": {"ruonia": ruonia},
                        "holdings": {'available': False, 'deferred': True} if run['config'].get('explorer', {}).get('capacity') else explorer.holdings(run['config'], entity)}
        raise KeyError("Unknown endpoint")


def make_server(root, host="127.0.0.1", port=8765):
    if host not in {"127.0.0.1", "localhost"}:
        raise ValueError("This local server binds to loopback only; use an SSH tunnel")
    api = API(root)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send(self, code, body, content_type):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store" if content_type.startswith("application/json") else "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_GET(self):
            # Restrict Host as well as the bind address (DNS rebinding protection).
            host = self.headers.get("Host", "").split(":", 1)[0].lower()
            if host not in {"127.0.0.1", "localhost"}:
                self.send(403, b'{"error":"Local Host required"}', "application/json")
                return
            url = urlsplit(self.path)
            try:
                if url.path.startswith("/api/"):
                    result = api.route(url.path, parse_qs(url.query))
                    self.send(200, encode(result).encode(), "application/json; charset=utf-8")
                    return
                assets = {"/": ("index.html", "text/html"), "/index.html": ("index.html", "text/html"),
                          "/app.js": ("app.js", "text/javascript"), "/styles.css": ("styles.css", "text/css"),
                          "/static/app.js": ("app.js", "text/javascript"), "/static/styles.css": ("styles.css", "text/css")}
                if url.path not in assets:
                    raise KeyError("Not found")
                name, mime = assets[url.path]
                self.send(200, (STATIC / name).read_bytes(), mime + "; charset=utf-8")
            except KeyError as exc:
                self.send(404, encode({"error": str(exc)}).encode(), "application/json")
            except ValueError as exc:
                self.send(400, encode({"error": str(exc)}).encode(), "application/json")
            except Exception:
                import traceback
                traceback.print_exc()
                self.send(500, b'{"error":"Could not read run; see server log"}', "application/json")

        def do_POST(self):
            self.send(405, b'{"error":"Read-only API; use the local CLI to submit jobs"}', "application/json")

    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def serve(root, host="127.0.0.1", port=8765, open_browser=False, *, strict_port=False, ready_file=None):
    from .ports import bind_available
    server = bind_available(lambda candidate: make_server(root, host, candidate), port, strict=strict_port)
    if ready_file is not None:
        import os
        ready = Path(ready_file)
        temporary = ready.with_suffix('.tmp')
        temporary.write_text(encode({'port': server.server_port, 'pid': os.getpid(),
                                    'base_url': f'http://127.0.0.1:{server.server_port}'}), encoding='utf-8')
        temporary.replace(ready)
    print(f"Alpha View: http://127.0.0.1:{server.server_port}/", flush=True)
    if open_browser:
        import webbrowser
        webbrowser.open(f"http://127.0.0.1:{server.server_port}/")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
