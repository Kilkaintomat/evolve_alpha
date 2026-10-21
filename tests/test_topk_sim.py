"""topk_sim: hand-checked toy case for the qlib TopkDropoutStrategy mechanics."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.topk_sim import simulate_topk_dropout


def _panel(dates, secids, ret, close=100.0, dividend=None, ruonia=0.0):
    idx = pd.MultiIndex.from_product([dates, secids], names=["begin", "secid"])
    df = pd.DataFrame(index=idx)
    df["ret"] = np.asarray(ret, dtype=float).reshape(len(dates) * len(secids))
    df["close"] = close
    df["dividend"] = 0.0 if dividend is None else np.asarray(dividend, dtype=float).reshape(-1)
    df["ruonia"] = ruonia
    return df


class TestTopkDropoutToy:
    def setup_method(self):
        self.dates = pd.date_range("2020-01-06", periods=4, freq="B")
        self.secids = ["A", "B", "C", "D"]
        # per-date rows [A, B, C, D]
        ret = [
            [0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0],
            [0.10, 0.0, 0.0, 0.0],   # A +10% on d2
            [0.0, 0.0, 0.0, 0.0],
        ]
        self.panel = _panel(self.dates, self.secids, ret)
        factor = pd.DataFrame(
            [[4.0, 3.0, 2.0, 1.0],
             [4.0, 3.0, 2.0, 1.0],
             [0.0, 3.0, 5.0, 1.0],   # d2: C becomes best, A worst
             [0.0, 3.0, 5.0, 1.0]],
            index=self.dates, columns=self.secids)
        self.factor = factor
        self.fee = 0.01  # exaggerated for visible arithmetic

    def test_hand_computed_path(self):
        r = simulate_topk_dropout(self.factor, self.panel, k=2, n_drop=1, fee=self.fee)
        eq = r["equity"]

        # d0: score is NaN (T+1 shift) -> no trades, all cash
        assert eq.iloc[0] == pytest.approx(1.0)

        # d1: buy top-2 (A, B): budget 0.5 each, invest 0.5/1.01, fee 0.5/1.01*0.01
        invest = 0.5 / (1 + self.fee)
        eq1 = 2 * invest  # cash goes to ~0
        assert eq.iloc[1] == pytest.approx(eq1, rel=1e-12)

        # d2: A earns +10%, score still ranks A,B on top -> no swap
        pos_a = invest * 1.10
        assert eq.iloc[2] == pytest.approx(pos_a + invest, rel=1e-12)

        # d3: scores of d2 apply: C(5) > B(3) > D(1) > A(0); A leaves combined
        # top-2 -> sell A (fee on the way out), buy C with all freed cash
        proceeds = pos_a * (1 - self.fee)
        pos_c = proceeds / (1 + self.fee)
        assert eq.iloc[3] == pytest.approx(pos_c + invest, rel=1e-12)

        # exactly one swap happened, book holds 2 names, B was NEVER touched
        assert r["swaps"] == 1
        assert r["mean_n_held"] == pytest.approx((0 + 2 + 2 + 2) / 4)
        assert r["net_pnl"] == pytest.approx(eq.iloc[-1] - 1.0, rel=1e-12)

    def test_no_reequalization_weights_drift(self):
        # B's position value must stay exactly at its entry size through d3
        # (never re-equalized), so equity minus the traded legs equals invest.
        r = simulate_topk_dropout(self.factor, self.panel, k=2, n_drop=1, fee=self.fee)
        invest = 0.5 / (1 + self.fee)
        pos_a_d2 = invest * 1.10
        pos_c_d3 = pos_a_d2 * (1 - self.fee) / (1 + self.fee)
        assert r["equity"].iloc[3] - pos_c_d3 == pytest.approx(invest, rel=1e-12)

    def test_dividend_enters_via_total_return_not_cash(self):
        # panel["ret"] is a TOTAL-return series (build_panel embeds 0.87*div), so a
        # dividend enters through ret; the dividend COLUMN is inert. A prior version
        # ALSO credited 0.87*div to cash, double-counting it (fixed 2026-07-23).
        dates = self.dates
        div = np.zeros((4, 1)); div[2, 0] = 1.0
        ret = np.zeros((4, 1)); ret[2, 0] = 0.0087   # net dividend already in total return
        panel = _panel(dates, ["A"], ret, close=100.0, dividend=div)
        factor = pd.DataFrame(1.0, index=dates, columns=["A"])
        r = simulate_topk_dropout(factor, panel, k=1, n_drop=1, fee=0.0)
        # bought on d1, holds through d2 -> one 0.87% gain, counted ONCE (not 2x)
        assert r["equity"].iloc[3] == pytest.approx(1.0 + 0.0087, rel=1e-9)
        # the dividend column alone (with ret=0) must NOT move the book
        panel0 = _panel(dates, ["A"], np.zeros((4, 1)), close=100.0, dividend=div)
        r0 = simulate_topk_dropout(factor, panel0, k=1, n_drop=1, fee=0.0)
        assert r0["equity"].iloc[3] == pytest.approx(1.0, rel=1e-12)

    def test_ulcer_and_martin_finite(self):
        rng = np.random.default_rng(7)
        dates = pd.date_range("2018-01-01", periods=260, freq="B")
        secids = [f"S{i}" for i in range(15)]
        ret = rng.normal(0, 0.02, size=(260, 15))
        panel = _panel(dates, secids, ret, ruonia=7.5)
        factor = pd.DataFrame(rng.normal(size=(260, 15)), index=dates, columns=secids)
        r = simulate_topk_dropout(factor, panel, k=10, n_drop=1)
        assert np.isfinite(r["ulcer"]) and r["ulcer"] >= 0
        assert np.isfinite(r["martin"])
        assert np.isfinite(r["net_pnl"])
        assert r["ruonia_cagr"] == pytest.approx(0.075, rel=0.05)
        # swaps bounded by one per bar
        assert r["swaps"] <= 260
        assert r["mean_n_held"] <= 10.0
