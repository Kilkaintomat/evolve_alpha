import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.calendar_targets import COLUMNS, calendar, simulate


def stamp(value):
    return pd.Timestamp("2015-03-" + value, tz="Europe/Moscow")


def snapshot(when, expiry, weight):
    return (stamp(when), stamp(expiry), "A", weight)


class CalendarTargetsTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "experiments/demo/target-weights-calendar.json").read_text())
        self.config.update(lot_sizes={"A": 1}, initial_cash=1000, fee_bps=0, participation=1)
        times = ["19 18:30", "19 19:31", "20 10:00", "20 10:01", "20 10:02", "20 10:03"]
        self.bars = pd.DataFrame({"bar_end": list(map(stamp, times)), "symbol": "A",
                                  "close": [10, 20, 15, 16, 17, 18], "volume": [100, 100, 100, 0, 2, 100]})

    def replay(self, *rows):
        return simulate(self.bars, pd.DataFrame(rows, columns=COLUMNS), self.config)

    def test_after_hours_signal_sized_from_known_price(self):
        tables = self.replay(snapshot("19 19:30", "20 18:30", .5))
        fills = tables["fills"]
        self.assertEqual(fills.shares.tolist(), [2, 48])
        self.assertEqual(fills.bar_end.tolist(), [stamp("20 10:02"), stamp("20 10:03")])
        self.assertTrue(fills.decision_at.eq(stamp("19 19:30")).all())
        self.assertEqual(tables["decisions"].status.tolist(), ["filled"])
        self.assertEqual(tables["account"].equity.iloc[-1], 1002)

    def test_intraday_expiry_and_partial_fill_on_deadline(self):
        stale = self.replay(snapshot("19 19:30", "19 18:30", .5))
        self.assertTrue(stale["fills"].empty)
        self.assertEqual(stale["decisions"].status.tolist(), ["expired"])
        partial = self.replay(snapshot("19 19:30", "20 10:02", .5))
        self.assertEqual(partial["fills"].shares.tolist(), [2])
        self.assertEqual(partial["positions"].iloc[-1].target_shares, 2)
        self.assertEqual(partial["decisions"].status.tolist(), ["expired"])

    def test_supersession_and_end_of_available_history(self):
        result = self.replay(snapshot("19 19:30", "20 18:30", .5),
                             snapshot("19 20:00", "20 18:30", -.5),
                             snapshot("20 10:03", "20 18:30", 0.))
        self.assertEqual(result["decisions"].status.tolist(), ["replaced", "filled", "pending_at_end"])
        self.assertEqual(result["fills"].shares.tolist(), [-2, -23])

    def test_inclusive_session_close_break_and_utc(self):
        self.config["sessions"] = [
            {"open": "2015-03-20T10:00+03:00", "close": "2015-03-20T10:02+03:00"},
            {"open": "2015-03-20T10:03+03:00", "close": "2015-03-20T11:00+03:00"}]
        s = pd.DataFrame([snapshot("19 19:30", "20 10:03", .5)], columns=COLUMNS)
        s["decision_at"] = s.decision_at.dt.tz_convert("UTC")
        result = simulate(self.bars, s, self.config)
        self.assertEqual(result["fills"].shares.tolist(), [2])
        self.assertEqual(result["decisions"].status.tolist(), ["expired"])
        for wrong in (self.config["sessions"][::-1], [], [{"open": "2015-03-20", "close": "2015-03-21"}]):
            with self.assertRaises(ValueError):
                calendar(dict(self.config, sessions=wrong))

    def test_cli_replay_and_legacy_dispatch(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bars = base / "bars.parquet"
            subprocess.run([sys.executable, str(ROOT / "experiments/demo/prepare_target_bars.py"),
                            "--two-sessions", "--output", str(bars)], check=True, capture_output=True)
            cli = [sys.executable, str(ROOT / "scripts/af.py"), "target-weights"]
            for version, config in (("v1", "target-weights.json"), ("v2", "target-weights-calendar.json")):
                bundle = base / version
                subprocess.run(cli + ["generate", "--bars", str(bars), "--config", "experiments/demo/" + config,
                                      "--output", str(bundle)], check=True, capture_output=True)
                for suffix in ("first", "repeat"):
                    subprocess.run(cli + ["evaluate", "--bars", str(bars), "--bundle", str(bundle),
                                          "--output", str(bundle) + suffix], check=True, capture_output=True)
                first, repeat = (json.loads((Path(str(bundle) + x) / "manifest.json").read_text())
                                 for x in ("first", "repeat"))
                self.assertEqual(first["artifacts"], repeat["artifacts"])
                self.assertEqual(first["status"], "complete")
