"""Execution engines: mode-A identity and bracket-order unit cases."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ts_alpha.config import TSAlphaConfig
from ts_alpha.exec_modes import (BracketParams, bracket_sim,
                                 grid_search_bracket, mode_a_stream)

CFG = TSAlphaConfig()
FEE = CFG.fee


def _panel_stock(close, open_=None, high=None, low=None, div=None,
                 start="2021-01-04") -> pd.DataFrame:
    n = len(close)
    idx = pd.bdate_range(start, periods=n)
    close = np.asarray(close, dtype=float)
    return pd.DataFrame({
        "open": np.asarray(open_ if open_ is not None else close, dtype=float),
        "high": np.asarray(high if high is not None else close, dtype=float),
        "low": np.asarray(low if low is not None else close, dtype=float),
        "close": close,
        "dividend": np.asarray(div if div is not None else np.zeros(n), dtype=float),
    }, index=idx)


def _sig(panel: pd.DataFrame, entries: dict[int, int]) -> pd.Series:
    s = pd.Series(0.0, index=panel.index)
    for pos, val in entries.items():
        s.iloc[pos] = float(val)
    return s


class TestModeA:
    def test_identity_with_hand_loop(self):
        rng = np.random.default_rng(7)
        idx = pd.bdate_range("2020-01-01", periods=300)
        ret = pd.Series(rng.normal(0, 0.02, 300), index=idx)
        s = pd.Series(rng.choice([-1.0, 0.0, 1.0], 300), index=idx)
        got = mode_a_stream(s, ret, FEE)
        exp = np.zeros(300)
        sv = s.values
        for t in range(300):
            pos = sv[t - 2] if t >= 2 else 0.0
            prev = sv[t - 1] if t >= 1 else 0.0
            exp[t] = pos * ret.values[t] - FEE * abs(prev - pos)
        assert np.allclose(got.values, exp)

    def test_flip_costs_two_fee_units(self):
        idx = pd.bdate_range("2020-01-01", periods=6)
        ret = pd.Series(0.0, index=idx)
        s = pd.Series([1.0, -1.0, 0.0, 0.0, 0.0, 0.0], index=idx)
        pnl = mode_a_stream(s, ret, FEE)
        # fill of +1 at bar1 (|1-0|), flip to -1 at bar2 (|-1-1|=2), exit at bar3
        assert pnl.iloc[1] == pytest.approx(-FEE)
        assert pnl.iloc[2] == pytest.approx(-2 * FEE)
        assert pnl.iloc[3] == pytest.approx(-FEE)


class TestBracket:
    def test_pt_hit_long(self):
        p = _panel_stock(close=[100, 100, 100, 100, 100],
                         high=[100, 100, 104, 100, 100])
        s = _sig(p, {0: 1})                       # decide bar0 -> entry close bar1
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.03, 0.05, 10), CFG)
        assert len(tr) == 1 and tr.iloc[0]["reason"] == "pt"
        assert tr.iloc[0]["exit"] == pytest.approx(103.0)
        assert pnl.sum() == pytest.approx(0.03 - 2 * FEE)

    def test_sl_hit_long(self):
        p = _panel_stock(close=[100, 100, 100, 100, 100],
                         low=[100, 100, 94, 100, 100])
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.03, 0.05, 10), CFG)
        assert tr.iloc[0]["reason"] == "sl"
        assert pnl.sum() == pytest.approx(-0.05 - 2 * FEE)

    def test_both_hit_resolves_to_sl(self):
        p = _panel_stock(close=[100, 100, 100, 100],
                         high=[100, 100, 106, 100],
                         low=[100, 100, 93, 100])
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.03, 0.05, 10), CFG)
        assert tr.iloc[0]["reason"] == "both_sl"
        assert pnl.sum() == pytest.approx(-0.05 - 2 * FEE)

    def test_gap_through_pt_fills_at_open(self):
        p = _panel_stock(close=[100, 100, 105, 105],
                         open_=[100, 100, 104.5, 105],
                         high=[100, 100, 105.5, 105])
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.03, 0.05, 10), CFG)
        assert tr.iloc[0]["reason"] == "pt_gap"
        assert tr.iloc[0]["exit"] == pytest.approx(104.5)
        assert pnl.sum() == pytest.approx(0.045 - 2 * FEE)

    def test_mhp_expiry_at_close(self):
        p = _panel_stock(close=[100, 100, 101, 102, 103])
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.10, 0.10, 2), CFG)
        assert tr.iloc[0]["reason"] == "mhp"
        assert tr.iloc[0]["exit"] == pytest.approx(102.0)
        assert pnl.sum() == pytest.approx(0.02 - 2 * FEE)

    def test_short_pt(self):
        p = _panel_stock(close=[100, 100, 100, 100],
                         low=[100, 100, 96.5, 100])
        s = _sig(p, {0: -1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.03, 0.05, 10), CFG)
        assert tr.iloc[0]["dir"] == -1
        assert tr.iloc[0]["reason"] == "pt"
        assert pnl.sum() == pytest.approx(0.03 - 2 * FEE)

    def test_flip_on_opposite_signal(self):
        p = _panel_stock(close=[100.0] * 8)
        s = _sig(p, {0: 1, 2: -1})
        pnl, dirs, tr = bracket_sim(s, p, BracketParams(0.5, 0.5, 10), CFG)
        # entry long at close bar1; opposite decided bar2 -> flip at close bar3
        assert (tr["reason"] == "flip").any()
        held = dirs[dirs != 0]
        assert held.iloc[0] == 1 and held.iloc[-1] == -1
        # fees: entry 1 + flip 2 + eos 1
        assert pnl.sum() == pytest.approx(-4 * FEE)

    def test_dividend_credit_long_and_short(self):
        div = [0, 0, 5.0, 0, 0]
        p = _panel_stock(close=[100.0] * 5, div=div)
        for direction, sign in ((1, +1), (-1, -1)):
            s = _sig(p, {0: direction})
            pnl, _, _ = bracket_sim(s, p, BracketParams(0.5, 0.5, 2), CFG)
            expected = sign * CFG.div_credit * 5.0 / 100.0 - 2 * FEE
            assert pnl.sum() == pytest.approx(expected), direction

    def test_suspension_gap_no_double_count(self):
        close = [100, 100, 101, np.nan, np.nan, 104, 104]
        p = _panel_stock(close=close)
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.5, 0.5, 3), CFG)
        # held=1 on bar2, NaN bars skip, held=2 bar5, held=3 bar6 -> mhp exit 104
        assert tr.iloc[0]["reason"] == "mhp"
        assert pnl.sum() == pytest.approx(0.04 - 2 * FEE)

    def test_eos_force_close(self):
        p = _panel_stock(close=[100, 100, 101, 102])
        s = _sig(p, {0: 1})
        pnl, _, tr = bracket_sim(s, p, BracketParams(0.5, 0.5, 10), CFG)
        assert tr.iloc[0]["reason"] == "eos"
        assert pnl.sum() == pytest.approx(0.02 - 2 * FEE)

    def test_signal_while_positioned_same_direction_ignored(self):
        p = _panel_stock(close=[100.0] * 7)
        s = _sig(p, {0: 1, 2: 1, 3: 1})
        _, _, tr = bracket_sim(s, p, BracketParams(0.5, 0.5, 10), CFG)
        assert len(tr) == 1                        # one trade, eos exit


class TestGrid:
    def test_grid_returns_member_of_grid(self):
        rng = np.random.default_rng(11)
        n = 320
        ret = rng.normal(0.0005, 0.02, n)
        close = 100 * np.cumprod(1 + ret)
        p = _panel_stock(close=close, high=close * 1.01, low=close * 0.99)
        s = pd.Series(rng.choice([-1.0, 0.0, 1.0], n, p=[0.2, 0.6, 0.2]),
                      index=p.index)
        sigma = float(pd.Series(ret).tail(63).std())
        bp = grid_search_bracket(s, p, sigma, CFG)
        assert bp.mhp in CFG.mhp_grid
        assert any(np.isclose(bp.pt, m * sigma) for m in CFG.pt_mults)
        assert any(np.isclose(bp.sl, m * sigma) for m in CFG.sl_mults)
