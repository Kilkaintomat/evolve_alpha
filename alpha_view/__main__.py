"""Agent-friendly CLI: all command results except serve are JSON."""
from __future__ import annotations

import argparse
import importlib
import json
import os
from pathlib import Path
import sqlite3
import sys
from urllib.parse import urlencode, urlsplit, urlunsplit

from .store import Store, encode


def validate_base_url(value):
    """Require an app origin; the web server currently serves at the root only."""
    if not value or any(character.isspace() or ord(character) < 32 for character in value) or "\\" in value:
        raise ValueError("Base URL must be an HTTP(S) origin without whitespace")
    parts = urlsplit(value)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("Base URL must include an HTTP(S) scheme and hostname")
    if parts.username is not None or parts.password is not None:
        raise ValueError("Base URL must not contain credentials")
    if parts.path not in {"", "/"} or "?" in value or "#" in value:
        raise ValueError("Base URL must not contain a path, query, or fragment")
    # Accessing port also rejects malformed values and ports outside 0..65535.
    port = parts.port
    if port == 0 or parts.netloc.endswith(":"):
        raise ValueError("Base URL must have a valid port")
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))


def run_url(base_url, run_id):
    return f"{base_url}/?{urlencode({'run': run_id})}"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m alpha_view", description="Lightweight live alpha experiment monitor")
    parser.add_argument("--root", default=os.environ.get("ALPHA_VIEW_ROOT", ".alpha_view"), help="Local SQLite/results directory")
    parser.add_argument("--base-url", default=os.environ.get("ALPHA_VIEW_BASE_URL", "http://127.0.0.1:8765"),
                        help="App origin for result links (or ALPHA_VIEW_BASE_URL); does not set the serve port")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="Read-only local web app")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--open", dest="open_browser", action="store_true", help="Open the local app in your browser")
    serve.add_argument("--plugin", action="append", default=[], help="Trusted Python module with register()")
    serve.add_argument("--strict-port", action="store_true", help="Fail instead of selecting the next free port")
    serve.add_argument("--ready-file", type=Path, help=argparse.SUPPRESS)
    submit = commands.add_parser("submit", help="Start a detached calculation from a JSON specification")
    submit.add_argument("spec", type=Path)
    submit.add_argument("--id", dest="run_id")
    submit.add_argument("--max-active", type=int, default=1)
    demo = commands.add_parser("demo", help="Start an explicitly synthetic 3-alpha + pool run")
    demo.add_argument("--bars", type=int, default=252)
    demo.add_argument("--delay", type=float, default=0.15)
    demo.add_argument("--seed", type=int, default=7)
    demo.add_argument("--max-active", type=int, default=1)
    for command in (submit, demo):
        command.add_argument("--no-view", action="store_true", help="Use the configured base URL without starting a new dashboard")
        command.add_argument("--view-port", type=int, default=8765, help="First dashboard port to try; occupied ports are skipped")
        command.add_argument("--view-plugin", action="append", default=[], help="Trusted metric plugin for the new dashboard")
        command.add_argument("--open", dest="open_browser", action="store_true", help="Also open the result in an available local browser")
    commands.add_parser("list", help="List runs")
    benchmark = commands.add_parser("update-ruonia", help="Download the official CBR index to the local benchmark snapshot")
    benchmark.add_argument("--from", dest="start", default="2010-01-11", help="First date, YYYY-MM-DD")
    benchmark.add_argument("--to", dest="end", help="Last date, YYYY-MM-DD (default: today)")
    for name in ("status", "cancel", "_worker", "_execute"):
        sub = commands.add_parser(name)
        sub.add_argument("run_id")
    load = commands.add_parser("import-report", help="Import completed financial_alphas_20261102 curves (requires pandas/pyarrow)")
    load.add_argument("path", type=Path)
    load.add_argument("--pattern", default="top20_*_test2025.parquet")
    load.add_argument("--limit", type=int, default=20)
    load.add_argument("--name")
    args = parser.parse_args(argv)
    try:
        base_url = validate_base_url(args.base_url)
        if args.command == "serve":
            for module in args.plugin:
                importlib.import_module(module).register()
            from .server import serve
            options = {}
            if args.strict_port:
                options['strict_port'] = True
            if args.ready_file is not None:
                options['ready_file'] = args.ready_file
            serve(args.root, port=args.port, open_browser=args.open_browser, **options)
            return 0
        if args.command == "_worker":
            from .runner import supervise
            supervise(args.root, args.run_id)
            return 0
        if args.command == "_execute":
            from .runner import execute
            return execute(args.root, args.run_id)
        if args.command in {"submit", "demo"}:
            from .runner import submit
            if not 0 <= args.view_port <= 65535:
                raise ValueError("View port must be in 0..65535")
            if args.command == "demo":
                spec = {"name": "Демо · 3 альфы и общий пул", "entrypoint": "alpha_view.demo:run",
                        "config": {"bars": args.bars, "delay": args.delay, "seed": args.seed}}
            else:
                spec = json.loads(args.spec.read_text(encoding="utf-8"))
            result = submit(args.root, spec, max_active=args.max_active, run_id=getattr(args, "run_id", None))
            if args.no_view:
                result["url"] = run_url(base_url, result["id"])
            else:
                from .launch import start_view
                try:
                    result['viewer'] = start_view(args.root, port=args.view_port, run_id=result['id'],
                                                  plugins=args.view_plugin, open_browser=args.open_browser)
                    result['url'] = result['viewer']['url']
                    Store(args.root).update_run(result['id'], viewer=result['viewer'])
                except (OSError, RuntimeError, ValueError) as exc:
                    # A view startup failure must not hide an already submitted job.
                    result['url'] = None
                    result['viewer_error'] = str(exc)
        elif args.command == "import-report":
            from .importers import load_financial_report
            from .sdk import RunWriter
            config, entities = load_financial_report(args.path, pattern=args.pattern, limit=args.limit)
            with RunWriter.create(args.root, args.name or config.get("name", args.path.name), config) as writer:
                for i, entity in enumerate(entities):
                    writer.entity(entity["id"], entity["label"], entity["kind"], entity["metadata"])
                    writer.append(entity["id"], entity["rows"])
                    writer.progress(i + 1, len(entities), f"Импорт: {entity['label']}")
                result = {"id": writer.run_id, "imported": len(entities), "url": run_url(base_url, writer.run_id)}
        elif args.command == "update-ruonia":
            from .benchmarks import download_index, save_index
            payload = download_index(args.start, args.end)
            destination = Path(args.root) / "benchmarks" / "ruonia_index.json"
            save_index(destination, payload)
            result = {"path": str(destination), "observations": len(payload["observations"]),
                      "first_date": payload["observations"][0]["date"],
                      "last_date": payload["observations"][-1]["date"], "source_url": payload["source_url"]}
        elif args.command == "list":
            result = {"runs": Store(args.root).list_runs()}
        elif args.command == "status":
            store = Store(args.root)
            result = {"run": store.get_run(args.run_id), "entities": store.entities(args.run_id), "events": store.events(args.run_id)}
        elif args.command == "cancel":
            result = Store(args.root).request_cancel(args.run_id)
        print(encode(result))
        return 0
    except (ValueError, KeyError, OSError, ImportError, RuntimeError, sqlite3.Error) as exc:
        print(encode({"error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
