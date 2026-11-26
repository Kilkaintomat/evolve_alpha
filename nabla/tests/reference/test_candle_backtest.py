"""Small synthetic tests; no market files, models, Redis or external jobs."""
from dataclasses import replace
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from alpha_pairs_candles import data, execution
from alpha_pairs_minute.frozen.src.pairs_minute import fast_replay as frozen
from alpha_pairs_minute.frozen.src.pairs_minute import signal_kernel
from alpha_pairs_minute.frozen.src.pairs_minute.replay import (
    CorporateAction, DayInputs, PortfolioState, ReplayConfig, Session, rollover_state,
)


def fixture():
    day = "20240110"
    daily = DayInputs(day, 1, 0.05, (0, 0), (1, 10), (1e6, 1e6),
                      (0.2963, 0.3097), ((Session(600, 608),), (Session(600, 608),)))
    left = {n: data.Candle(day, n - 1, 110, 114, 109, 110, Decimal(10000)) for n in range(601, 609)}
    right = {n: data.Candle(day, n - 1, 100, 100, 100, 100, Decimal(10000)) for n in range(601, 609)}
    config = ReplayConfig(1, 0.7, 1e6, 0.1, 50, 1, 0.1, 3)
    return daily, left, right, config


class CandleInputs(unittest.TestCase):
    def test_stream_days_and_completed_clock(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "2024.csv"
            path.write_text(";".join(data.HEADER) + "\n"
                "20240110;100000;100;102;99;101;20\n"
                "20240111;100100;100;102;99;101;30\n")
            values = iter(data.read_days(path))
            day, bars = next(values)
            self.assertEqual(day, "20240110")
            self.assertEqual(bars[601].available_at, 601)
            self.assertEqual(bars[601].volume, Decimal(20))
            self.assertEqual(next(values)[0], "20240111")
            with self.assertRaises(StopIteration):
                next(values)

    def test_holdout_year_refused_before_open(self):
        for year in (2025, 2026):
            with self.subTest(year=year), patch.object(Path, "open", side_effect=AssertionError("opened")):
                with self.assertRaisesRegex(ValueError, "2014–2024"):
                    next(data.read_days(Path(str(year) + ".csv")))

    def test_bad_rows_are_not_sorted_dropped_or_silently_coerced(self):
        bad = [
            "20250110;100000;100;102;99;101;20\n",  # renamed holdout file
            "20240230;100000;100;102;99;101;20\n",
            "20240110;100001;100;102;99;101;20\n",
            "20240110;100000;100;99;98;101;20\n",
            "20240110;100000;100;102;99;101;-20\n",
            "20240110;100000;100;102;99;101;20\n" * 2,
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "2024.csv"
            for row in bad:
                with self.subTest(row=row):
                    path.write_text(";".join(data.HEADER) + "\n" + row)
                    with self.assertRaises(ValueError):
                        list(data.read_days(path))

    def test_hlc3_units_and_frozen_buffers(self):
        daily, left, right, _ = fixture()
        p = data.prepare_day(left, right, daily)
        raw = data.prepare_day(left, right, daily, volume_policy="legacy_units")
        self.assertEqual(p.rows[0, 7], 10000 * 111)
        self.assertEqual(p.rows[0, 6], 1000)
        self.assertEqual(raw.rows[0, 6], 10000)
        self.assertEqual(p.rows[0, 1], 110 * (1 - 5 / 20000))
        self.assertFalse(p.rows.flags.writeable)
        with self.assertRaises(ValueError):
            p.rows.setflags(write=True)
        for volume in (Decimal(21), Decimal("10000.00000000000000000000000000001")):
            with self.subTest(volume=volume):
                right[601] = replace(right[601], volume=volume)
                with self.assertRaisesRegex(ValueError, "fractional"):
                    data.prepare_day(left, right, daily)

    def test_missing_leg_and_terminal_mark_only(self):
        daily, left, right, _ = fixture()
        del right[604]
        del right[608]
        p = data.prepare_day(left, right, daily)
        self.assertTrue(np.isnan(p.rows[3, 11]))
        np.testing.assert_array_equal(p.rows[-1, 5:9], 0)
        self.assertTrue(np.isfinite(p.rows[-1, 11]))
        with self.assertRaisesRegex(ValueError, "whole core leg"):
            data.prepare_day(left, {}, daily)
        left[601] = replace(left[601], day="20240111")
        with self.assertRaisesRegex(ValueError, "availability"):
            data.prepare_day(left, right, daily)


class IntervalMoney(unittest.TestCase):
    def test_postanchor_partial_fill_and_commission_both_sides(self):
        for spread in (0, 2, 5, 10):
            for leg in (0, 1):
                for side in (-1, 1):
                    with self.subTest(spread=spread, leg=leg, side=side):
                        order = np.array([1, 601, side, side, 20, 20, 1000, 2000], dtype=np.int64)
                        rates = np.array([0.1, 0.1, 990000, 880000], dtype=float)
                        volumes = np.array([1040, 2080], dtype=np.int64)
                        values = np.array([990000 + 40 * 103, 880000 + 80 * 206], dtype=float)
                        daily, _, _, _ = fixture()
                        p = data.prepare_day(*fixture()[1:3], daily)
                        c = np.array([1, 0.7, 1e6, 0.1, 50, 1, 0.1, 3])
                        row = np.array([603, 999, 1001, 1999, 2001, 30, 60, 0, 0, 1000, 2000, 0.5])
                        state, fills, fees = np.zeros(5), np.zeros(2), np.zeros(2)
                        fill = execution._runner(False, spread).__globals__["_fill"]
                        args = (order, rates, leg, 7, state, p.daily, c, volumes, values, row, fills, fees)
                        fill(*args)
                        price = round((103 if leg == 0 else 206) * (1 + side * spread / 20000), 6)
                        notional = round(7 * daily.round_lots[leg] * price, 2)
                        fee = round(notional * daily.commission_rates[leg] * 3 / 10000, 2)
                        self.assertEqual(state[0], -side * notional - fee)
                        self.assertEqual(state[1 + leg], side * 7)
                        self.assertEqual(fees[leg], fee)
                        fill(*args)
                        self.assertEqual(order[4 + leg], 6)
                        self.assertEqual(order[6 + leg], (1000, 2000)[leg])

    def test_no_samebar_or_stale_flow_fill(self):
        daily, left, right, config = fixture()
        p = data.prepare_day(left, right, daily)
        value = execution.run_day(p, np.full(8, 2), config, compiled=False, diagnostic=True)
        self.assertFalse(value.trace[0, 5:7].any())
        self.assertTrue(value.trace[1:, 5:7].any())
        self.assertGreater(sum(value.commissions), 0)
        # Direct guard: accumulated capacity cannot fill on a leg with no fresh flow.
        order = np.array([1, 601, 1, -1, 20, 20, 0, 0], dtype=np.int64)
        state, fills, fees = np.zeros(5), np.zeros(2), np.zeros(2)
        fill = execution._runner(False, 0).__globals__["_fill"]
        for now, flow in ((601, 100), (602, 0)):
            row = np.array([now, 1, 1, 1, 1, flow, 0, 0, 0, 1, 1, 1], dtype=float)
            fill(order, np.zeros(4), 0, 7, state, p.daily, np.zeros(8),
                 np.array([100, 100]), np.array([100, 100]), row, fills, fees)
        self.assertFalse(state.any())

    def test_prefix_invariance_and_frozen_globals_unchanged(self):
        daily, left, right, config = fixture()
        before = frozen._fill, signal_kernel._fill, signal_kernel._kernel_modes
        p = data.prepare_day(left, right, daily)
        codes = np.array([2, 2, 1, 1, 0, -2, -2, 0])
        a = execution.run_day(p, codes, config, compiled=False, diagnostic=True)
        later = {n: replace(b, high=b.high + 50, close=b.close + 10) if n >= 606 else b
                 for n, b in left.items()}
        b = execution.run_day(data.prepare_day(later, right, daily), codes, config,
                              compiled=False, diagnostic=True)
        np.testing.assert_array_equal(a.trace[:5], b.trace[:5])
        self.assertEqual(before, (frozen._fill, signal_kernel._fill, signal_kernel._kernel_modes))
        bad = codes.astype(float)
        with self.assertRaisesRegex(ValueError, "integer mode"):
            execution.run_day(p, bad, config, compiled=False)

    def test_compiled_python_parity(self):
        daily, left, right, config = fixture()
        p = data.prepare_day(left, right, daily)
        modes = np.array([2, 2, 1, 0, -2, -2, -1, 0])
        a = execution.run_day(p, modes, config, compiled=False, diagnostic=True)
        b = execution.run_day(p, modes, config, compiled=True, diagnostic=True)
        self.assertEqual(a.final_state, b.final_state)
        self.assertEqual(a.commissions, b.commissions)
        self.assertEqual(a.sampled_drawdown, b.sampled_drawdown)
        np.testing.assert_array_equal(a.trace, b.trace)

    def test_zero_spread_complete_flow_matches_existing_frozen_money_body(self):
        daily, left, right, config = fixture()
        p = data.prepare_day(left, right, daily, spread_bps=0)
        modes = np.frombuffer(np.array([2, 2, 1, 0, -2, -2, -1, 0], dtype=np.int8).tobytes(), dtype=np.int8)
        old = signal_kernel.run_prepared_modes(p, modes, config, compiled=False, diagnostic=True)
        new = execution.run_day(p, modes, config, spread_bps=0, compiled=False, diagnostic=True)
        self.assertEqual(old.final_state, new.final_state)
        self.assertEqual(old.commissions, new.commissions)
        np.testing.assert_array_equal(old.trace, new.trace)

    def test_missing_row_requires_zero_mode_and_terminal_has_no_fills(self):
        daily, left, right, config = fixture()
        del right[604]
        del right[608]
        p = data.prepare_day(left, right, daily)
        self.assertGreater(left[608].volume, 0)  # one fresh leg cannot rescue terminal flow
        np.testing.assert_array_equal(p.rows[-1, 5:9], 0)
        modes = np.full(8, 2)
        with self.assertRaisesRegex(ValueError, "signal modes"):
            execution.run_day(p, modes, config, compiled=False)
        modes[3] = 0
        a = execution.run_day(p, modes, config, compiled=False, diagnostic=True)
        self.assertFalse(a.trace[-1, 5:7].any())
        self.assertTrue(a.end_observed)

    def test_effective_CA_and_lot_rollover_use_existing_host_primitive(self):
        state = PortfolioState(100, 4, -2, 2, 0)
        action = CorporateAction("20240111", (2, 3), (2, 1))
        rolled = rollover_state(state, previous_day="20240110", execution_day="20240111",
            actions=(action,), previous_round_lots=(1, 10), current_round_lots=(1, 5), dividend_factor=0.87)
        self.assertEqual(rolled.cash, round(100 + 4 * 2 * 0.87 - 2 * 5 * 3 * 0.87, 6))
        self.assertEqual((rolled.left_lots, rolled.right_lots), (8, -4))
        future = replace(action, day="20240112")
        with self.assertRaises(ValueError):
            rollover_state(state, previous_day="20240110", execution_day="20240111",
                actions=(future,), previous_round_lots=(1, 10), current_round_lots=(1, 10), dividend_factor=0.87)
