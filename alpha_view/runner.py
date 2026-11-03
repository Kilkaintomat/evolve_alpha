"""Detached, time-bounded workers; the dashboard never executes code."""
from __future__ import annotations

import hashlib
import importlib
import inspect
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
import traceback

from .sdk import Cancelled, RunWriter
from .store import Store, TERMINAL, now

PROJECT = Path(__file__).resolve().parent.parent
ENTRYPOINT = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*:[A-Za-z_]\w*\Z")


def environment():
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONUNBUFFERED"] = "1"
    return env


def submit(root, spec, *, max_active=1, run_id=None):
    """Submit trusted local Python code. Duplicate explicit IDs fail atomically."""
    if not isinstance(spec, dict):
        raise ValueError("Run specification must be a JSON object")
    allowed = {"name", "entrypoint", "config", "max_seconds"}
    unknown = set(spec) - allowed
    if unknown:
        raise ValueError(f"Unknown specification keys: {sorted(unknown)}")
    entrypoint = spec.get("entrypoint", "")
    if not isinstance(entrypoint, str) or not ENTRYPOINT.fullmatch(entrypoint):
        raise ValueError("entrypoint must have module:function format")
    timeout = spec.get("max_seconds", 3600)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("max_seconds must be finite and positive")
    if max_active < 1:
        raise ValueError("max_active must be positive")
    if not isinstance(spec.get("config", {}), dict):
        raise ValueError("config must be a JSON object")
    config = dict(spec.get("config", {}))
    if entrypoint == "alpha_view.demo:run":
        config["synthetic"] = True
        config.setdefault("initial_capital", 1_000_000)
        config.setdefault("currency", "RUB")
        config.setdefault("protocol_id", "synthetic_close_next_bar_v1")
    store = Store(root)
    run = store.create_run(spec.get("name", entrypoint), config, run_id=run_id,
                           status="queued", entrypoint=entrypoint, max_active=max_active, max_seconds=timeout)
    folder = store.root / "logs"
    folder.mkdir(exist_ok=True)
    try:
        with (folder / f"{run['id']}.log").open("ab", buffering=0) as log:
            worker = subprocess.Popen([sys.executable, "-m", "alpha_view", "--root", str(store.root),
                                       "_worker", run["id"]], cwd=PROJECT, env=environment(),
                                      stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                      start_new_session=True, close_fds=True)
        store.update_run(run["id"], supervisor_pid=worker.pid)
        # Reap children for long-lived SDK/agent callers without blocking submit.
        threading.Thread(target=worker.wait, daemon=True).start()
    except Exception as exc:
        store.update_run(run["id"], status="failed", error=f"Could not start worker: {exc}", finished_at=now())
        raise
    return store.get_run(run["id"])


def _stop(child):
    if child.poll() is not None:
        return
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        child.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        child.wait(timeout=5)


def supervise(root, run_id):
    store = Store(root)
    run = store.get_run(run_id)
    if run["status"] in TERMINAL:
        return
    if run["cancel_requested"]:
        store.update_run(run_id, status="cancelled", finished_at=now())
        return
    interrupted = []
    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, lambda signum, frame: interrupted.append(signum))
    child = None
    started = time.monotonic()
    store.update_run(run_id, status="running", started_at=now(), heartbeat_at=now(), supervisor_pid=os.getpid())
    try:
        child = subprocess.Popen([sys.executable, "-m", "alpha_view", "--root", str(store.root),
                                  "_execute", run_id], cwd=PROJECT, env=environment(),
                                 stdin=subprocess.DEVNULL, start_new_session=True)
        store.update_run(run_id, worker_pid=child.pid)
        last_heartbeat = 0.0
        while child.poll() is None:
            state = store.get_run(run_id)
            elapsed = time.monotonic() - started
            if state["cancel_requested"] or interrupted:
                _stop(child)
                store.update_run(run_id, status="cancelled", finished_at=now())
                return
            if elapsed > run["max_seconds"]:
                _stop(child)
                store.update_run(run_id, status="failed", error="Time limit exceeded", finished_at=now())
                return
            if elapsed - last_heartbeat >= 2:
                store.update_run(run_id, heartbeat_at=now())
                last_heartbeat = elapsed
            time.sleep(0.2)
        state = store.get_run(run_id)
        if state["cancel_requested"] or child.returncode == 130:
            status = "cancelled"
        else:
            status = "completed" if child.returncode == 0 else "failed"
        details = {"status": status, "exit_code": child.returncode, "finished_at": now(), "heartbeat_at": now()}
        if status == "failed" and not state.get("error"):
            details["error"] = f"Worker exited with code {child.returncode}; see logs/{run_id}.log"
        store.update_run(run_id, **details)
    except Exception as exc:
        store.update_run(run_id, status="failed", error=str(exc), finished_at=now())
        raise
    finally:
        if child is not None:
            _stop(child)


def execute(root, run_id):
    writer = RunWriter(root, run_id)
    run = writer.store.get_run(run_id)
    try:
        writer.check_cancelled()
        module_name, function_name = run["entrypoint"].split(":")
        module = importlib.import_module(module_name)
        function = getattr(module, function_name)
        path = inspect.getsourcefile(function)
        provenance = {"python": sys.version, "entrypoint": run["entrypoint"]}
        if path and Path(path).is_file():
            provenance.update(source_file=str(Path(path).resolve()), source_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
        writer.store.update_run(run_id, implementation=provenance)
        writer.log(f"Started {run['entrypoint']}")
        function(writer, run["config"])
        writer.check_cancelled()
        writer.log("Calculation finished")
        return 0
    except Cancelled:
        return 130
    except Exception as exc:
        writer.store.update_run(run_id, error=f"{type(exc).__name__}: {exc}")
        writer.log(f"Failed: {type(exc).__name__}: {exc}")
        traceback.print_exc()
        return 1
