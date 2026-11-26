import json
import runpy
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from alpha_factory.calendar_targets import simulate

rule = runpy.run_path(str(ROOT / "components/risk/signal_close_stop_v1.py"))
generate = rule["generate"]
hit = rule["stop_loss_hit"]


class SignalCloseStopTests(unittest.TestCase):
    def test_inclusive_long_short_and_disabled(self):
        for side, before, at, beyond in (("long", 98.01, 98, 94), ("short", 101.99, 102, 109)):
            self.assertFalse(hit(100, before, side, 200))
            self.assertTrue(hit(100, at, side, 200))
            self.assertTrue(hit(100, beyond, side, 200))
            self.assertFalse(hit(100, beyond, side, None))
        for invalid in (0, True, -100, 10000):
            with self.assertRaises(ValueError):
                hit(100, 97, "long", invalid)

    def test_evening_gap_exits_only_filled_shares_in_next_session(self):
        cfg = json.loads((ROOT / "experiments/demo/signal-close-stop.json").read_text())
        cfg.update(lot_sizes={"A": 1, "B": 1}, initial_cash=10000, participation=.1, fee_bps=0)
        times = [pd.Timestamp("2015-03-" + t, tz="Europe/Moscow") for t in
                 ("19 18:29", "19 18:30", "19 19:30", "20 10:01", "20 10:02")]
        params = dict(cfg["parameters"], entry_at=times[0].isoformat(), entry_valid_until=times[4].isoformat(),
                      entry_weights={"A": .2, "B": -.2}, stop_loss_bps=200)
        # Only the long leg fills before the close. An observed after-hours gap triggers the exit.
        bars = pd.DataFrame([(t, symbol, price, vol) for t, data in zip(times, [
            [(100, 100), (100, 100)], [(100, 30), (100, 0)], [(93, 0)], [(89, 10), (100, 100)],
            [(88, 100), (100, 100)]], strict=True)
                             for symbol, (price, vol) in zip("AB", data)],
                            columns=["bar_end", "symbol", "close", "volume"])
        signals = generate(bars, ["A", "B"], params)
        self.assertEqual(signals.decision_at.tolist(), [times[0]] * 2 + [times[2]] * 2)
        self.assertEqual(signals.weight.tolist(), [.2, -.2, 0., 0.])
        pd.testing.assert_frame_equal(signals, generate(bars[bars.bar_end <= times[2]], ["A", "B"], params))
        result = simulate(bars, signals, cfg)
        self.assertEqual(result["fills"].shares.tolist(), [3, -1, -2])
        self.assertEqual(result["fills"].price.tolist(), [100, 89, 88])
        self.assertEqual(result["fills"].bar_end.tolist(), [times[1], times[3], times[4]])
        self.assertEqual(result["positions"].tail(2).shares.tolist(), [0, 0])
        self.assertEqual(result["decisions"].status.tolist(), ["replaced", "filled"])
        disabled = generate(bars, ["A", "B"], dict(params, stop_loss_bps=None))
        self.assertEqual(disabled.decision_at.tolist(), [times[0], times[0]])
