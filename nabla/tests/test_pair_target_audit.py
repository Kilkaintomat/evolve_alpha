import runpy
import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "backtests/pairs-minute/reference")]
from alpha_factory.pair_target_audit import observe
from alpha_pairs_candles import data, walk_forward
from alpha_pairs_minute.frozen.src.pairs_minute.replay import PortfolioState

fixture = runpy.run_path(str(ROOT / "tests/reference/test_candle_backtest.py"))["fixture"]


class PairDecisionAuditTests(unittest.TestCase):
    def compare(self, modes, config_change=None, initial=None):
        daily, left, right, config = fixture()
        if config_change:
            config = replace(config, **config_change)
        prepared = data.prepare_day(left, right, daily)
        original = walk_forward.run_day
        modes = np.array(modes)
        control = original(prepared, modes, config, initial, diagnostic=True, compiled=False)
        journals = []
        for external in (False, True):
            journal = []
            with observe(external, journal, 5):
                result = walk_forward.run_day(prepared, modes, config, initial, diagnostic=True)
            self.assertIs(walk_forward.run_day, original)
            np.testing.assert_array_equal(result.trace, control.trace)
            self.assertEqual(result.final_state, control.final_state)
            journals.append(journal)
        self.assertEqual(*journals)
        return journals[0], control

    def test_reversal_books_old_order_before_sizing_new_orders(self):
        rows, _ = self.compare([2, -2, -2, -2, 0, 0, 0, 0])
        reverse = [r for r in rows if r["decision_at"].minute == 2]
        self.assertEqual(len(reverse), 2)
        self.assertTrue(all(r["replacing"] and r["action"] == "enter" for r in reverse))
        for r in reverse:
            self.assertNotEqual(r["before_settle_shares"], r["after_settle_shares"])
            self.assertEqual(r["order_shares"], r["target_shares"] - r["after_settle_shares"])
            self.assertNotEqual(r["target_shares"], r["before_settle_shares"] + r["order_shares"])

        # On this reversal settlement changes the required order, while the target stays the same.
        policy = runpy.run_path(str(ROOT / "strategies/pairs-minute/baseline/position_policy.py"))
        lots = tuple(r["round_lot"] for r in reverse)
        prices = tuple(r["sizing_price"] for r in reverse)
        earlier = tuple(r["before_settle_shares"] // r["round_lot"] for r in reverse)
        self.assertEqual(policy["target_shares"]("enter", -2, 1e6, earlier, lots, prices),
                         tuple(r["target_shares"] for r in reverse))

    def test_settlement_crossing_fractional_target_changes_rounding(self):
        policy = runpy.run_path(str(ROOT / "strategies/pairs-minute/baseline/position_policy.py"))
        # Desired left exposure is 10.5 lots. Round the delta toward zero.
        for held, expected in [(10, 100), (11, 110)]:
            self.assertEqual(policy["target_shares"]("enter", -2, 1050, (held, 0), (10, 1), (10., 10.)),
                             (expected, -105))

    def test_loss_close_and_reentry_feedback(self):
        rows, control = self.compare([2] * 8, initial=PortfolioState(-1000000., 10, -1, 2, 0))
        self.assertTrue(control.terminated_by_loss)
        self.assertTrue(all(r["loss_triggered"] and r["target_shares"] == 0 for r in rows))
        self.assertEqual(len(rows), 2)
        rows, _ = self.compare([1] * 8, initial=PortfolioState(0., -5, 1, 2, 1))
        self.assertTrue(any(r["reentry"] and r["action"] == "enter" and r["mode"] == 1 for r in rows))
