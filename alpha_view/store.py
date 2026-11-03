"""Atomic run/series storage. No imports from the research environment."""
from __future__ import annotations

import contextlib
import datetime as dt
import json
import math
from pathlib import Path
import re
import sqlite3
import uuid


SCHEMA_VERSION = 1
TERMINAL = {"completed", "failed", "cancelled"}
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}\Z")
DERIVED = {"equity", "pnl", "drawdown", "turnover_cash", "traded_volume",
           "cumulative_turnover", "pnl_per_turnover_bps"}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("ID must contain 1–160 ASCII letters, digits, '.', '-' or '_'")
    return value


def configuration(value):
    if value is not None and not isinstance(value, dict):
        raise ValueError("config must be a JSON object")
    result = dict(value or {})
    for key, default in (("initial_capital", 1.0), ("periods_per_year", 252)):
        number = result.setdefault(key, default)
        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number) or number <= 0:
            raise ValueError(f"{key} must be finite and positive")
    convention = result.setdefault("turnover_convention", "full_traded_notional_over_previous_nav")
    if convention != "full_traded_notional_over_previous_nav":
        raise ValueError("Convert turnover to full traded notional / previous NAV before recording")
    encode(result)
    return result


def canonical_time(value):
    if not isinstance(value, str):
        raise ValueError("time must be an ISO date or ISO timestamp")
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
    except (ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid ISO time: {value!r}") from exc


def validate_rows(rows):
    cleaned = []
    previous = None
    for raw in rows:
        row = dict(raw)
        row["time"] = canonical_time(row.get("time"))
        if previous is not None and row["time"] <= previous:
            raise ValueError("Series must have strictly increasing, unique timestamps")
        previous = row["time"]
        for key in ("net_return", "turnover"):
            if key not in row or row[key] is None:
                raise ValueError(f"Missing required value: {key}")
        for key, value in row.items():
            if key == "time":
                continue
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,79}", key):
                raise ValueError(f"Invalid series field: {key!r}")
            if key in DERIVED:
                raise ValueError(f"{key} is derived by Alpha View; submit raw net_return/turnover")
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)):
                raise ValueError(f"{key} must be a finite number or null")
        if row["net_return"] <= -1:
            raise ValueError("net_return <= -100% is not supported by the positive-NAV protocol")
        if row["turnover"] < 0:
            raise ValueError("turnover must be nonnegative")
        if row.get('max_abs_weight') is not None and row['max_abs_weight'] < 0:
            raise ValueError('max_abs_weight must be nonnegative')
        cleaned.append(row)
    return cleaned


class Store:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "runs.sqlite3"
        with self.connect() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError(f"Unsupported database schema {version}")
            # Concurrent first-time viewers can race while enabling WAL. SQLite
            # does not always apply its busy timeout to this journal-mode change.
            import time
            for attempt in range(100):
                try:
                    db.execute("PRAGMA journal_mode=WAL")
                    break
                except sqlite3.OperationalError as exc:
                    if 'locked' not in str(exc).lower() or attempt == 99:
                        raise
                    time.sleep(.05)
            db.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, record TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS entities (
                    run_id TEXT NOT NULL REFERENCES runs(id), id TEXT NOT NULL,
                    record TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (run_id, id));
                CREATE TABLE IF NOT EXISTS points (
                    run_id TEXT NOT NULL, entity_id TEXT NOT NULL,
                    time TEXT NOT NULL, record TEXT NOT NULL,
                    PRIMARY KEY (run_id, entity_id, time),
                    FOREIGN KEY (run_id, entity_id) REFERENCES entities(run_id, id));
                CREATE TABLE IF NOT EXISTS events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL REFERENCES runs(id), record TEXT NOT NULL);
            """)
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    @contextlib.contextmanager
    def connect(self):
        db = sqlite3.connect(str(self.path), timeout=15)
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _get(db, run_id):
        found = db.execute("SELECT record FROM runs WHERE id=?", (run_id,)).fetchone()
        if found is None:
            raise KeyError(f"Unknown run: {run_id}")
        return json.loads(found[0])

    @staticmethod
    def _put(db, run):
        run["updated_at"] = now()
        db.execute("UPDATE runs SET record=? WHERE id=?", (encode(run), run["id"]))

    def create_run(self, name, config=None, *, run_id=None, status="running", entrypoint=None, max_active=None, max_seconds=3600):
        run_id = identifier(run_id or uuid.uuid4().hex[:12])
        if not isinstance(name, str) or not name.strip() or len(name) > 300:
            raise ValueError("Run name must contain 1–300 characters")
        if status not in {"queued", "running"}:
            raise ValueError("A new run must be queued or running")
        cfg = configuration(config)
        record = {"id": run_id, "name": name, "schema_version": SCHEMA_VERSION,
                  "status": status, "config": cfg, "entrypoint": entrypoint,
                  "created_at": now(), "updated_at": now(), "heartbeat_at": now(),
                  "progress": {"current": 0, "total": None, "message": "Ожидание запуска"},
                  "cancel_requested": False, "max_seconds": max_seconds}
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if max_active is not None:
                active = sum(json.loads(r[0])["status"] not in TERMINAL for r in db.execute("SELECT record FROM runs"))
                if active >= max_active:
                    raise ValueError(f"Already {active} active run(s); use --max-active explicitly or wait")
            db.execute("INSERT INTO runs(id,record) VALUES (?,?)", (run_id, encode(record)))
        return record

    def get_run(self, run_id):
        with self.connect() as db:
            run = self._get(db, run_id)
            run["entity_count"] = db.execute("SELECT count(*) FROM entities WHERE run_id=?", (run_id,)).fetchone()[0]
            return run

    def list_runs(self):
        with self.connect() as db:
            runs = []
            for record, count in db.execute("SELECT r.record, count(e.id) FROM runs r LEFT JOIN entities e ON r.id=e.run_id GROUP BY r.id"):
                run = json.loads(record)
                run["entity_count"] = count
                runs.append(run)
        return sorted(runs, key=lambda r: r["created_at"], reverse=True)

    def update_run(self, run_id, **changes):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = self._get(db, run_id)
            if run["status"] in TERMINAL:
                return run
            run.update(changes)
            self._put(db, run)
            return run

    def request_cancel(self, run_id):
        return self.update_run(run_id, cancel_requested=True, status="cancelling")

    def add_entity(self, run_id, entity_id, label=None, kind="alpha", metadata=None):
        identifier(entity_id)
        if kind not in {"alpha", "pool"}:
            raise ValueError("Entity kind must be alpha or pool")
        record = {"id": entity_id, "label": label or entity_id, "kind": kind,
                  "metadata": metadata or {}, "updated_at": now()}
        encode(record)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = self._get(db, run_id)
            if run["status"] in TERMINAL:
                raise ValueError("Cannot edit a finished run")
            db.execute("INSERT INTO entities(run_id,id,record) VALUES (?,?,?)", (run_id, entity_id, encode(record)))
            self._put(db, run)
        return record

    def append(self, run_id, entity_id, rows):
        rows = validate_rows(rows)
        if not rows:
            return
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = self._get(db, run_id)
            if run["status"] in TERMINAL or run["cancel_requested"]:
                raise ValueError("Run is finished or cancellation was requested")
            entity = db.execute("SELECT record FROM entities WHERE run_id=? AND id=?", (run_id, entity_id)).fetchone()
            if entity is None:
                raise KeyError(f"Register entity first: {entity_id}")
            last = db.execute("SELECT max(time) FROM points WHERE run_id=? AND entity_id=?", (run_id, entity_id)).fetchone()[0]
            if last is not None and rows[0]["time"] <= last:
                raise ValueError("Append overlaps existing data; timestamps must increase (no silent overwrite)")
            db.executemany("INSERT INTO points(run_id,entity_id,time,record) VALUES (?,?,?,?)",
                           ((run_id, entity_id, row["time"], encode(row)) for row in rows))
            meta = json.loads(entity[0])
            meta["updated_at"] = now()
            db.execute("UPDATE entities SET record=?, revision=revision+1 WHERE run_id=? AND id=?", (encode(meta), run_id, entity_id))
            run["heartbeat_at"] = now()
            self._put(db, run)

    def entities(self, run_id):
        with self.connect() as db:
            self._get(db, run_id)
            return [dict(json.loads(r), revision=v) for r, v in db.execute(
                "SELECT record,revision FROM entities WHERE run_id=? ORDER BY id", (run_id,))]

    def snapshot(self, run_id, entity_id):
        with self.connect() as db:
            db.execute("BEGIN")
            row = db.execute("SELECT record,revision FROM entities WHERE run_id=? AND id=?", (run_id, entity_id)).fetchone()
            if row is None:
                raise KeyError(f"Unknown entity: {entity_id}")
            points = [json.loads(r[0]) for r in db.execute("SELECT record FROM points WHERE run_id=? AND entity_id=? ORDER BY time", (run_id, entity_id))]
            return dict(json.loads(row[0]), revision=row[1]), points

    def log(self, run_id, message):
        event = {"time": now(), "message": str(message)[:8000]}
        with self.connect() as db:
            db.execute("INSERT INTO events(run_id,record) VALUES (?,?)", (run_id, encode(event)))

    def events(self, run_id, limit=100):
        with self.connect() as db:
            return [json.loads(r[0]) for r in reversed(db.execute(
                "SELECT record FROM events WHERE run_id=? ORDER BY seq DESC LIMIT ?", (run_id, min(max(limit, 1), 1000))).fetchall())]
