"""Integration test: load val panel, run backtest on a couple of simple factors,
check champion_report metrics are finite and realized_beta is near 0.

We use the VAL partition only (never test), with ALPHA_PARTITION unset so the
loader allows 'val' access.
"""
from __future__ import annotations

import math
import os

import numpy as np
import pandas as pd
import pytest

# Mark entire module so it can be skipped if data is absent
pytestmark = pytest.mark.skipif(
    not os.path.exists("data/panel/val.parquet"),
    reason="data/panel/val.parquet not available",
)


def _load_val():
    from foundation.panel_loader import load_panel
    return load_panel("val", include_warmup=True)


def _momentum_factor(panel: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Simple 20-bar momentum: cumulative return over the trailing window."""
    ret_wide = panel["ret"].unstack("secid")
    factor = ret_wide.rolling(window, min_periods=window // 2).sum()
    return factor.dropna(how="all")


def _reversal_factor(panel: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """Short-term reversal: negative 5-bar cumulative return."""
    ret_wide = panel["ret"].unstack("secid")
    factor = -ret_wide.rolling(window, min_periods=window // 2).sum()
    return factor.dropna(how="all")


class TestIntegration:
    @pytest.fixture(scope="class")
    @classmethod
    def panel(cls):
        return _load_val()

    def test_momentum_backtest_finite_metrics(self, panel):
        from factor_portfolio.backtest import run_long_short
        from factor_portfolio.report import champion_report
        from foundation.market_series import market_return

        factor = _momentum_factor(panel)
        bt = run_long_short(factor, panel, basis="resid")

        mkt = market_return(panel)
        report = champion_report(
            bt.net_returns,
            market=mkt,
            turnover=bt.turnover,
            n_trials=2,
        )
        assert math.isfinite(report["sharpe"]), "sharpe is nan/inf"
        assert math.isfinite(report["calmar"]), "calmar is nan/inf"
        assert math.isfinite(report["cagr"]), "cagr is nan/inf"
        assert math.isfinite(report["max_drawdown"]), "max_drawdown is nan/inf"
        assert 0.0 <= report["hit_rate"] <= 1.0
        assert report["max_drawdown"] >= 0.0
        assert math.isfinite(report["turnover"])

    def test_momentum_realized_beta_near_zero(self, panel):
        """Dollar-neutral residualized LS portfolio should have near-zero market beta."""
        from factor_portfolio.backtest import run_long_short
        from factor_portfolio.report import champion_report
        from foundation.market_series import market_return

        factor = _momentum_factor(panel)
        bt = run_long_short(factor, panel, basis="resid")
        mkt = market_return(panel)
        report = champion_report(bt.net_returns, market=mkt)
        beta = report["realized_beta"]
        assert math.isfinite(beta), "realized_beta is nan/inf"
        assert abs(beta) < 0.5, f"realized_beta={beta:.3f} too far from 0"

    def test_reversal_backtest_finite(self, panel):
        from factor_portfolio.backtest import run_long_short
        from factor_portfolio.report import champion_report

        factor = _reversal_factor(panel)
        bt = run_long_short(factor, panel, basis="resid")
        report = champion_report(bt.net_returns, n_trials=2)
        assert math.isfinite(report["sharpe"])
        assert math.isfinite(report["net_pnl"])

    def test_dollar_neutral_weights(self, panel):
        """factor_to_weights_wide must produce sum(w) ~ 0 and sum|w| = 1 per bar."""
        from foundation.signal_from_factor import factor_to_weights_wide

        factor = _momentum_factor(panel).iloc[:20]  # first 20 bars only
        weights = factor_to_weights_wide(factor)
        row_sums = weights.sum(axis=1)
        row_abs_sums = weights.abs().sum(axis=1)
        active_rows = row_abs_sums[row_abs_sums > 1e-8]
        assert (row_sums[active_rows.index].abs() < 1e-6).all(), \
            "weights are not dollar-neutral (sum != 0)"
        assert (active_rows - 1.0).abs().max() < 1e-6, \
            "active rows should have sum|w| = 1"

    def test_cost_nonzero_for_active_strategy(self, panel):
        """Any actively-traded strategy should incur positive commission costs."""
        from factor_portfolio.backtest import run_long_short

        # Momentum strategy trades frequently enough to generate non-zero cost
        factor = _momentum_factor(panel)
        bps = 3.0
        bt = run_long_short(factor, panel, basis="raw", commission_bps=bps)
        # Active bars (after warmup period) should have positive cost
        active_cost = bt.cost[bt.cost > 0.0]
        assert len(active_cost) > 0, "momentum strategy should incur some transaction costs"

        # Zero-commission run should have zero cost
        bt_nocost = run_long_short(factor, panel, basis="raw", commission_bps=0.0)
        assert float(bt_nocost.cost.sum()) == 0.0
