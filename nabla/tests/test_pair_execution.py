from pathlib import Path
from dataclasses import replace
from decimal import Decimal
import runpy
import sys
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "backtests/pairs-minute/reference")]
from alpha_factory import pair_execution as pair
from alpha_factory.target_shares import COLUMNS, schedule
from alpha_pairs_minute.frozen.src.pairs_minute.replay import PortfolioState
from alpha_pairs_candles import data, walk_forward
from alpha_factory.pair_target_audit import observe

fixture = runpy.run_path(str(ROOT / "tests/reference/test_candle_backtest.py"))["fixture"]


class PairExecutionTests(unittest.TestCase):
    def setUp(self):
        daily, left, right, self.config = fixture()
        self.day = data.prepare_day(left, right, daily)
        self.open = pd.Timestamp(self.day.day, tz="Europe/Moscow") + pd.Timedelta(hours=10)

    def signals(self, *packets):
        rows = [(str(t), self.open + pd.Timedelta(minutes=t), self.open + pd.Timedelta(minutes=end),
                 symbol, shares) for t, end, targets in packets for symbol, shares in zip(pair.SYMBOLS, targets)]
        return pd.DataFrame(rows, columns=COLUMNS)

    def test_historical_reversal_records_settlement_before_new_order(self):
        journal = []
        with observe(False, journal, 5):
            reference = walk_forward.run_day(self.day, np.array([2, -2, -2, -2, 0, 0, 0, 0]), self.config, None, diagnostic=True)
        targets = pd.DataFrame(journal)[COLUMNS]
        with patch.object(walk_forward, "run_day", side_effect=AssertionError("replayed modes")):
            traces, _, fills, _ = pair.simulate([self.day], [], targets, self.config, 5)
        np.testing.assert_array_equal(traces[self.day.day], reference.trace[:, pair.REF_COLUMNS])
        on_replace = fills[fills.minute_msk.eq(602)]
        self.assertEqual(on_replace.decision_id.tolist(), [targets.decision_id.iloc[0]] * 2)
        self.assertEqual(on_replace.shares.tolist(), [-1000, 1000])
        self.assertEqual(on_replace.price.tolist(), [110.97225, 100.025])
        cash = 0.
        for minute, group in fills.groupby("minute_msk"):
            for fill in group.itertuples():
                cash -= round(fill.shares * fill.price, 2) + fill.fee
            self.assertAlmostEqual(cash, traces[self.day.day][minute - 601, 9], places=8)

    def test_partial_settlement_at_inclusive_deadline_then_cancel(self):
        signals = self.signals((1, 2, (-10000, 10000)))
        traces, _, fills, _ = pair.simulate([self.day], [], signals, self.config, 5)
        self.assertEqual(fills.minute_msk.tolist(), [602, 602])
        self.assertEqual(fills.shares.tolist(), [-1000, 900])
        np.testing.assert_array_equal(traces[self.day.day][1:, 5:7], np.zeros((7, 2)))
        _, _, same_minute, _ = pair.simulate([self.day], [], self.signals((1, 1, (-10, 10))), self.config, 5)
        self.assertTrue(same_minute.empty)

    def test_right_full_fill_precedes_left_settlement_on_replacement(self):
        daily, left, right, config = fixture()
        right[602] = replace(right[602], volume=Decimal(100000))
        day = data.prepare_day(left, right, daily)
        signals = self.signals((1, 8, (-10000, 1000)), (2, 8, (0, 0)))
        events = {stamp.minute + 600: decision for stamp, decision in
                  schedule(signals, {"CHMF": 1, "NLMK": 10}).items()}
        trace, fills, _ = pair.day_replay(day, events, PortfolioState(cash=0.123), config, 5)
        self.assertEqual([(row[3], row[4]) for row in fills if row[2] == 602],
                         [("NLMK", 1000), ("CHMF", -1000)])
        cash = .123
        for _, _, minute, _, shares, price, fee in fills:
            if minute == 602:
                cash -= round(shares * price, 2) + fee
        self.assertEqual(trace[1, 9], cash)

    def test_price_in_ledger_uses_historical_six_decimal_rounding(self):
        daily, left, right, config = fixture()
        price = 100.2345675
        left[602] = replace(left[602], open=price, high=price, low=price, close=price, volume=Decimal(10000))
        day = data.prepare_day(left, right, daily, spread_bps=0)
        _, _, fills, _ = pair.simulate([day], [], self.signals((1, 8, (1, 0))), config, 0)
        self.assertEqual(fills.price.tolist(), [round(price, 6)])

    def test_reject_outside_session_and_invalid_lot(self):
        for signals in (self.signals((0, 8, (-10, 10))), self.signals((8, 10, (1, 10))),
                        self.signals((1, 8, (1, 1)))):
            with self.subTest(signals=signals), self.assertRaises(ValueError):
                pair.simulate([self.day], [], signals, self.config, 5)
