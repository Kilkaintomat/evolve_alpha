"""Storage/API/worker integration without binding sockets or external services."""

import datetime as dt
import json
import math
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import unittest
from unittest import mock
import uuid

from alpha_view import demo
from alpha_view.importers import load_financial_report
from alpha_view.metrics import enrich_series, summarize
from alpha_view.runner import submit
from alpha_view.sdk import Cancelled, RunWriter
from alpha_view.server import API
from alpha_view.store import Store, TERMINAL


def observation(day=1, net_return=0.01, turnover=1.0):
    return {"time": "2025-01-{:02d}".format(day), "net_return": net_return, "turnover": turnover}


class StoreAPIIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = Store(self.root)
        self.writer = RunWriter.create(self.root, "Accounting integration", {"initial_capital": 100.0}, run_id="test")
        self.writer.entity("alpha", "One alpha")

    def test_sql_failure_rolls_back_whole_append_and_revision(self):
        # Force failure after the first valid row is inserted, inside the actual
        # SQLite transaction, rather than only exercising pre-write validation.
        with self.store.connect() as db:
            db.execute("""CREATE TRIGGER fail_second_point BEFORE INSERT ON points
                        WHEN NEW.time = '2025-01-02T00:00:00.000000Z'
                        BEGIN SELECT RAISE(ABORT, 'injected write failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.writer.append("alpha", [observation(1), observation(2)])
        meta, rows = self.store.snapshot("test", "alpha")
        self.assertEqual(rows, [])
        self.assertEqual(meta["revision"], 0)
        with self.store.connect() as db:
            db.execute("DROP TRIGGER fail_second_point")
        self.writer.append("alpha", [observation(1), observation(2)])
        meta, rows = self.store.snapshot("test", "alpha")
        self.assertEqual(len(rows), 2)
        self.assertEqual(meta["revision"], 1)

    def test_bad_batch_and_timestamp_collisions_never_partially_append(self):
        with self.assertRaises(ValueError):
            self.writer.append('alpha',[dict(observation(),max_abs_weight=-.1)])
        self.assertEqual(self.store.snapshot('test','alpha')[1],[])
        invalid = observation(2)
        invalid["turnover"] = float("nan")
        with self.assertRaises(ValueError):
            self.writer.append("alpha", [observation(1), invalid])
        self.assertEqual(self.store.snapshot("test", "alpha")[1], [])
        row = observation()
        row["time"] = "2025-01-01T03:00:00+03:00"
        self.writer.append("alpha", [row])
        stored = self.store.snapshot("test", "alpha")[1]
        self.assertEqual(stored[0]["time"], "2025-01-01T00:00:00.000000Z")
        with self.assertRaises(ValueError):
            self.writer.append("alpha", [observation(1), observation(2)])
        self.assertEqual(len(self.store.snapshot("test", "alpha")[1]), 1)

    def test_terminal_run_results_are_immutable(self):
        with self.writer:
            self.writer.append("alpha", [observation()])
        self.assertEqual(self.store.get_run("test")["status"], "completed")
        with self.assertRaises(ValueError):
            self.writer.append("alpha", [observation(2)])
        with self.assertRaises(ValueError):
            self.writer.entity("late")
        self.store.update_run("test", status="running", config={"initial_capital": 2})
        self.assertEqual(self.store.get_run("test")["status"], "completed")
        self.assertEqual(self.store.get_run("test")["config"]["initial_capital"], 100)

    def test_context_exit_honors_cancellation_even_without_more_checkpoints(self):
        with self.writer:
            self.writer.append("alpha", [observation()])
            self.store.request_cancel("test")
        self.assertEqual(self.store.get_run("test")["status"], "cancelled")

    def test_cooperative_cancel_blocks_further_rows_and_marks_cancelled(self):
        with self.assertRaises(Cancelled):
            with self.writer:
                self.store.request_cancel("test")
                self.writer.append("alpha", [observation()])
        self.assertEqual(self.store.get_run("test")["status"], "cancelled")
        self.assertEqual(self.store.snapshot("test", "alpha")[1], [])

    def test_sampled_api_keeps_exact_full_history_metrics_and_cache_updates(self):
        start = dt.date(2025, 1, 1)
        rows = [{"time": (start + dt.timedelta(days=i)).isoformat(),
                 "net_return": math.sin(i / 11.0) * 0.025,
                 "turnover": 0.5 + (i % 7) / 10.0,
                 "names": i % 13, "universe_size": 20 + (i % 11),
                 "max_abs_weight": (i % 13) / 100} for i in range(180)]
        self.writer.append("alpha", rows)
        api = API(self.root)
        result = api.route("/api/runs/test/entities/alpha", {"max_points": ["20"]})
        self.assertEqual(result["total_points"], len(rows))
        self.assertTrue(result["sampled"])
        self.assertLessEqual(len(result["series"]), 20)
        self.assertEqual(result["entity"]["metrics"], summarize(rows, initial_capital=100))
        self.assertAlmostEqual(result["entity"]["metrics"]["holdings_mean"], sum(r["names"] for r in rows) / 180)
        self.assertEqual(result["entity"]["metrics"]["universe_max"], 30)
        self.assertAlmostEqual(result['entity']['metrics']['max_abs_weight_mean'],
                               sum(r['max_abs_weight'] for r in rows) / 180)
        complete = enrich_series(rows, initial_capital=100)
        self.assertAlmostEqual(min(r["drawdown"] for r in result["series"]), min(r["drawdown"] for r in complete))
        self.assertAlmostEqual(result["series"][-1]["equity"], complete[-1]["equity"])
        json.dumps(result, allow_nan=False)
        extra = {"time": (start + dt.timedelta(days=180)).isoformat(), "net_return": -0.01, "turnover": 2}
        self.writer.append("alpha", [extra])
        refreshed = api.route("/api/runs/test/entities/alpha", {})
        self.assertEqual(refreshed["entity"]["metrics"]["n_bars"], 181)
        self.assertEqual(refreshed["entity"]["metrics"], summarize(rows + [extra], initial_capital=100))
        self.assertEqual(len(api.cache), 1)

    def test_demo_engine_runs_through_normalized_sdk_config(self):
        config = {"bars": 25, "delay": 0, "batch_size": 7, "seed": 11,
                  "initial_capital": 10000, "synthetic": True,
                  "currency": "RUB", "protocol_id": demo.PROTOCOL}
        with RunWriter.create(self.root, "Actual synthetic engine", config, run_id="demo") as writer:
            demo.run(writer, writer.store.get_run(writer.run_id)["config"])
        api = API(self.root)
        view = api.route("/api/runs/demo", {})
        self.assertEqual(view["run"]["status"], "completed")
        self.assertEqual(view["run"]["progress"]["current"], 25)
        self.assertEqual(len(view["entities"]), 4)
        self.assertEqual(sum(e["kind"] == "pool" for e in view["entities"]), 1)
        for entity in view["entities"]:
            self.assertEqual(entity["metrics"]["n_bars"], 25)
            self.assertGreater(entity["metrics"]["turnover_total"], 0)
        pool = next(e for e in view["entities"] if e["kind"] == "pool")
        alphas = [e for e in view["entities"] if e["kind"] == "alpha"]
        self.assertNotAlmostEqual(pool["metrics"]["pnl"], sum(e["metrics"]["pnl"] for e in alphas) / 3)

    def test_real_financial_curve_import_through_sdk(self):
        report = Path(__file__).resolve().parents[1] / "reports" / "financial_alphas_20261102"
        if not report.is_dir():
            self.skipTest("local financial report fixture unavailable")
        try:
            import pandas  # noqa: F401
            import pyarrow  # noqa: F401
        except ImportError:
            self.skipTest("optional pandas/pyarrow unavailable")
        config, entities = load_financial_report(report, pattern="top20_cash_assets_test2025.parquet", limit=1)
        with RunWriter.create(self.root, "Imported ledger", config, run_id="imported") as writer:
            for entity in entities:
                writer.entity(entity["id"], entity["label"], entity["kind"], entity["metadata"])
                writer.append(entity["id"], entity["rows"])
        result = API(self.root).route("/api/runs/imported", {})
        self.assertEqual(result["run"]["status"], "completed")
        self.assertEqual(result["entities"][0]["metrics"]["n_bars"], 254)
        self.assertAlmostEqual(result["entities"][0]["metrics"]["pnl"], 0.15917317766773986)
        stored = self.store.snapshot("imported", entities[0]["id"])[1]
        self.assertIn("frozen", stored[0])
        self.assertIsInstance(stored[0]["frozen"], float)


class DetachedRunnerIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "runs"
        self.module_name = "alpha_view_test_tasks_" + uuid.uuid4().hex
        (Path(self.temp.name) / (self.module_name + ".py")).write_text(
            "import time\n"
            "def fail(writer, config):\n"
            "    raise RuntimeError('intentional integration failure')\n"
            "def block(writer, config):\n"
            "    writer.log('waiting in test worker')\n"
            "    time.sleep(30)\n",
            encoding="utf-8",
        )
        search = self.temp.name + (os.pathsep + os.environ["PYTHONPATH"] if os.environ.get("PYTHONPATH") else "")
        self.env = mock.patch.dict(os.environ, {"PYTHONPATH": search})
        self.env.start()
        self.store = Store(self.root)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        try:
            for run in self.store.list_runs():
                if run["status"] not in TERMINAL:
                    self.store.request_cancel(run["id"])
                    self.wait_terminal(run["id"])
        finally:
            self.env.stop()
            self.temp.cleanup()

    def wait_terminal(self, run_id, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = self.store.get_run(run_id)
            if state["status"] in TERMINAL:
                return state
            time.sleep(0.04)
        self.fail("worker did not terminate within {} seconds: {}".format(timeout, state))

    def start(self, function, max_seconds=10, run_id=None):
        return submit(self.root, {"name": "Runner integration", "entrypoint": self.module_name + ":" + function,
                                  "config": {}, "max_seconds": max_seconds}, run_id=run_id)

    def test_detached_demo_finishes_with_four_entities(self):
        run = submit(self.root, {"name": "Detached demo", "entrypoint": "alpha_view.demo:run",
                                 "config": {"bars": 10, "delay": 0}, "max_seconds": 10})
        state = self.wait_terminal(run["id"])
        self.assertEqual(state["status"], "completed", state.get("error"))
        self.assertEqual(state["exit_code"], 0)
        self.assertEqual(len(self.store.entities(run["id"])), 4)
        self.assertEqual(len(state["implementation"]["source_sha256"]), 64)

    def test_worker_exception_is_recorded_and_allows_next_job(self):
        run = self.start("fail")
        state = self.wait_terminal(run["id"])
        self.assertEqual(state["status"], "failed")
        self.assertIn("intentional integration failure", state["error"])
        self.assertNotEqual(state["exit_code"], 0)
        next_run = self.start("fail")
        self.assertNotEqual(next_run["id"], run["id"])
        self.assertEqual(self.wait_terminal(next_run["id"])["status"], "failed")

    def test_timeout_terminates_noncooperative_worker(self):
        run = self.start("block", max_seconds=0.25)
        state = self.wait_terminal(run["id"])
        self.assertEqual(state["status"], "failed")
        self.assertEqual(state["error"], "Time limit exceeded")

    def test_cancellation_stops_worker_and_active_limit_is_atomic(self):
        run = self.start("block")
        with self.assertRaisesRegex(ValueError, "active"):
            self.start("fail")
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if any("waiting in test worker" in event["message"] for event in self.store.events(run["id"])):
                break
            time.sleep(0.04)
        else:
            self.fail("worker did not reach its noncooperative calculation")
        self.store.request_cancel(run["id"])
        state = self.wait_terminal(run["id"])
        self.assertEqual(state["status"], "cancelled")
        with self.assertRaises(ProcessLookupError):
            os.kill(state["worker_pid"], 0)


if __name__ == "__main__":
    unittest.main()
