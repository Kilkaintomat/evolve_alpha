"""ALPHA_STAGE2_BOOK switch (stat-tests audit 2026-07-17, action items 1-2, 4).

The stage-2 V1 book layer historically came from the tz walk-forward simulator
(RUONIA cash parking, per-window top_k tuner). The exp_15/16 contour trades the
top-k/drop-1 book of factor_portfolio.topk_sim, so DSR/PBO/correlation series
should be buildable on that book. The switch is additive: default "tz" keeps the
existing behaviour untouched; "topk" swaps only the book construction.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


def _panel(dates, secids, ret, close=100.0, dividend=None, ruonia=0.0):
    idx = pd.MultiIndex.from_product([dates, secids], names=["begin", "secid"])
    df = pd.DataFrame(index=idx)
    df["ret"] = np.asarray(ret, dtype=float).reshape(len(dates) * len(secids))
    df["close"] = close
    df["dividend"] = 0.0 if dividend is None else np.asarray(dividend, dtype=float).reshape(-1)
    df["ruonia"] = ruonia
    return df


class TestStage2BookEnv:
    def test_default_is_tz(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.delenv("ALPHA_STAGE2_BOOK", raising=False)
        assert stage2_book() == "tz"

    def test_env_topk(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "topk")
        assert stage2_book() == "topk"

    def test_unknown_value_raises(self, monkeypatch):
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "bogus")
        with pytest.raises(ValueError):
            stage2_book()

    def test_read_at_call_time_not_import_time(self, monkeypatch):
        # foundation-style import-time env constants are a known gotcha; the
        # switch must react to the env of the CALL, not of the import.
        from factor_portfolio.stage2_book import stage2_book
        monkeypatch.delenv("ALPHA_STAGE2_BOOK", raising=False)
        assert stage2_book() == "tz"
        monkeypatch.setenv("ALPHA_STAGE2_BOOK", "topk")
        assert stage2_book() == "topk"


class TestTopkV1Book:
    def setup_method(self):
        rng = np.random.default_rng(42)
        self.dates = pd.date_range("2019-01-01", periods=260, freq="B")
        self.secids = [f"S{i:02d}" for i in range(12)]
        ret = rng.normal(0.0003, 0.02, size=(260, 12))
        self.panel = _panel(self.dates, self.secids, ret, ruonia=7.5)
        self.factor = pd.DataFrame(rng.normal(size=(260, 12)),
                                   index=self.dates, columns=self.secids)
        self.start, self.stop = self.dates[60], self.dates[199]

    def test_daily_frame_contract(self):
        from factor_portfolio.stage2_book import topk_v1_book
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert {"ret", "cash_frac"} <= set(res.daily.columns)
        # documented full-investment assumption (audit item 2): cash_frac = 0
        assert (res.daily["cash_frac"] == 0.0).all()
        assert res.daily.index[0] == self.start
        assert res.daily.index[-1] == self.stop
        for key in ("sharpe", "calmar", "sortino", "max_drawdown", "net_pnl",
                    "martin", "ulcer"):
            assert key in res.metrics, key
        assert "net" not in res.metrics and "equity" not in res.metrics

    def test_prefix_causality_vs_full_sim(self):
        # Truncating the panel at sim_stop must not change any bar before it
        # (the sim is forward-only); this pins audit item 4: the window handling
        # adds no second lag and no look-back distortion.
        from factor_portfolio.stage2_book import topk_v1_book
        from factor_portfolio.topk_sim import simulate_topk_dropout
        full = simulate_topk_dropout(self.factor, self.panel, k=10, n_drop=1,
                                     fee=3e-4, sim_start=self.start)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        expected = full["net"].loc[:self.stop]
        assert len(expected) == len(res.daily)
        assert np.allclose(res.daily["ret"].to_numpy(), expected.to_numpy(),
                           rtol=0.0, atol=0.0)

    def test_metrics_match_truncated_window(self):
        from factor_portfolio.stage2_book import topk_v1_book
        from factor_portfolio.topk_sim import simulate_topk_dropout
        keep = self.panel.index.get_level_values("begin") <= self.stop
        card = simulate_topk_dropout(self.factor, self.panel.loc[keep],
                                     k=10, n_drop=1, fee=3e-4, sim_start=self.start)
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        for key in ("net_pnl", "calmar", "sharpe", "max_drawdown", "ulcer", "martin"):
            assert res.metrics[key] == pytest.approx(card[key], rel=0, abs=0), key

    def test_selection_series_full_investment(self):
        # With cash_frac=0 the long-book comparison series is exactly ret - mkt
        # (audit item 8: the pointwise identity at full investment).
        from factor_portfolio.stage2_book import topk_v1_book
        from foundation.tz_walkforward import selection_series
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        rng = np.random.default_rng(7)
        mkt = pd.Series(rng.normal(0.0, 0.01, len(res.daily)), index=res.daily.index)
        sel = selection_series(res.daily, mkt, "long")
        assert np.allclose(sel.to_numpy(),
                           (res.daily["ret"] - mkt).to_numpy(), rtol=0.0, atol=0.0)

    def test_contour_params_from_env(self, monkeypatch):
        # defaults k=10/n_drop=1/fee=3bp follow the live tk contour envs
        from factor_portfolio.stage2_book import topk_v1_book
        monkeypatch.setenv("ALPHA_TK_TOPK", "5")
        res = topk_v1_book(self.factor, self.panel,
                           sim_start=self.start, sim_stop=self.stop)
        assert res.metrics["mean_n_held"] <= 5.0


def test_run_stage2_default_tz_path_preserved():
    """T-05-15 style guard: the tz book construction line stays verbatim in the
    default branch of run_stage2.py; the switch only adds an opt-in branch."""
    src = (ROOT / "scripts" / "run_stage2.py").read_text()
    assert "run_walkforward(val_panel, F_val, sim_start=GATE_START, sim_stop=GATE_END)" in src
    assert "stage2_book" in src
