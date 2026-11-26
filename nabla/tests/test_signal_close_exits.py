import json
import runpy
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RULE = runpy.run_path(str(ROOT / "components/risk/signal_close_stop_v1.py"))
GENERATE = RULE["generate"]
TAKE = RULE["take_profit_hit"]


class CloseExitTests(unittest.TestCase):
    def setUp(self):
        self.times = pd.to_datetime(["2015-03-19 18:29", "2015-03-19 18:30", "2015-03-19 19:30",
                                     "2015-03-20 10:01", "2015-03-20 10:02"]).tz_localize("Europe/Moscow")
        self.params = json.loads((ROOT / "experiments/demo/signal-close-exits.json").read_text())["parameters"]
        self.params.update(entry_at=self.times[0], entry_weights={"A": .2, "B": -.2},
                           stop_loss_bps=None, take_profit_bps=None, trailing_stop_bps=None)

    def bars(self, a, b):
        return pd.DataFrame([(t, s, p) for t, aa, bb in zip(self.times, a, b, strict=True)
                             for s, p in (("A", aa), ("B", bb)) if p is not None],
                            columns=["bar_end", "symbol", "close"])

    def test_take_profit_boundaries(self):
        for side, below, at in (("long", 101.99, 102), ("short", 98.01, 98)):
            self.assertFalse(TAKE(100, below, side, 200))
            self.assertTrue(TAKE(100, at, side, 200))
            self.assertFalse(TAKE(100, at, side, None))
        for value in (True, 0, -1, 1.5):
            with self.assertRaises(ValueError):
                TAKE(100, 101, "long", value)

    def test_trailing_close_carries_long_high_and_short_low_overnight(self):
        for a, b in (([100, 120, 130, 117, 150], [100, 100, None, None, 100]),
                     ([100, 100, None, None, 100], [100, 80, 70, 77, 50])):
            bars = self.bars(a, b)
            params = dict(self.params, trailing_stop_bps=1000)
            result = GENERATE(bars, ["A", "B"], params)
            self.assertEqual(result.decision_at.tolist(), [self.times[0]]*2 + [self.times[3]]*2)
            self.assertEqual(result.weight.tolist(), [.2, -.2, 0., 0.])
            for end in self.times:
                prefix = GENERATE(bars[bars.bar_end <= end], ["A", "B"], params)
                pd.testing.assert_frame_equal(prefix, result[result.decision_at <= end])

    def test_simultaneous_exit_signals_create_one_flatten(self):
        bars = self.bars([100, 105, 105, 105, 105], [100, 105, 105, 105, 105])
        for params in (dict(self.params, take_profit_bps=500), dict(self.params, stop_loss_bps=500),
                       dict(self.params, take_profit_bps=500, stop_loss_bps=500, trailing_stop_bps=500)):
            result = GENERATE(bars, ["A", "B"], params)
            self.assertEqual(result.decision_at.tolist(), [self.times[0]]*2 + [self.times[1]]*2)
            self.assertEqual(result.weight.tolist(), [.2, -.2, 0., 0.])
        self.assertEqual(len(GENERATE(bars, ["A", "B"], self.params)), 2)
