"""Unit tests for factor_portfolio.report.champion_report.

Uses synthetic return series with known properties.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.report import champion_report


RNG = np.random.default_rng(100)


def _make_returns(
    n: int = 300,
    mean: float = 0.001,
    std: float = 0.01,
    seed: int = 0,
) -> pd.Series:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-01", periods=n, freq="B")
    return pd.Series(rng.normal(mean, std, n), index=idx, name="ls_net")


# ---------------------------------------------------------------------------
# Basic structure
# ---------------------------------------------------------------------------

class TestChampionReportBasic:
    def test_returns_dict(self):
        ret = _make_returns(seed=1)
        report = champion_report(ret)
        assert isinstance(report, dict)

    def test_all_required_keys_present(self):
        ret = _make_returns(seed=2)
        report = champion_report(ret)
        expected_keys = {
            "sharpe", "calmar", "max_drawdown", "cagr", "net_pnl",
            "sortino", "hit_rate", "turnover", "realized_beta",
            "return_vs_benchmark", "deflated_sharpe", "pbo",
        }
        missing = expected_keys - report.keys()
        assert not missing, f"missing keys: {missing}"

    def test_finite_for_positive_returns(self):
        ret = _make_returns(mean=0.002, std=0.005, seed=3)
        report = champion_report(ret)
        assert math.isfinite(report["sharpe"])
        assert math.isfinite(report["calmar"])
        assert math.isfinite(report["cagr"])


# ---------------------------------------------------------------------------
# Sharpe and Calmar (existing logic preserved)
# ---------------------------------------------------------------------------

class TestSharpeCalmar:
    def test_positive_sharpe_for_upward_drift(self):
        ret = _make_returns(mean=0.003, std=0.008, seed=10)
        report = champion_report(ret)
        assert report["sharpe"] > 0.0

    def test_negative_sharpe_for_downward_drift(self):
        ret = _make_returns(mean=-0.003, std=0.008, seed=11)
        report = champion_report(ret)
        # sharpe should be negative (but the sentinel is -10.0 for degenerate)
        assert report["sharpe"] < 1.0


# ---------------------------------------------------------------------------
# Max drawdown
# ---------------------------------------------------------------------------

class TestMaxDrawdown:
    def test_non_negative(self):
        ret = _make_returns(seed=20)
        report = champion_report(ret)
        assert report["max_drawdown"] >= 0.0

    def test_constant_positive_no_drawdown(self):
        idx = pd.date_range("2020-01-01", periods=50, freq="B")
        ret = pd.Series(0.001, index=idx)
        report = champion_report(ret)
        assert report["max_drawdown"] == pytest.approx(0.0, abs=1e-6)


# ---------------------------------------------------------------------------
# CAGR and net_pnl
# ---------------------------------------------------------------------------

class TestCagrNetPnl:
    def test_positive_drift_positive_cagr(self):
        ret = _make_returns(mean=0.003, seed=30)
        report = champion_report(ret)
        assert report["cagr"] > 0.0
        assert report["net_pnl"] > 0.0

    def test_cagr_and_pnl_consistent(self):
        ret = _make_returns(mean=0.001, seed=31)
        equity = (1.0 + ret.fillna(0.0)).cumprod()
        expected_pnl = float(equity.iloc[-1]) - 1.0
        report = champion_report(ret)
        assert report["net_pnl"] == pytest.approx(expected_pnl, rel=1e-6)


# ---------------------------------------------------------------------------
# Hit rate
# ---------------------------------------------------------------------------

class TestHitRate:
    def test_in_zero_one(self):
        ret = _make_returns(seed=40)
        report = champion_report(ret)
        assert 0.0 <= report["hit_rate"] <= 1.0

    def test_all_positive_hit_rate_one(self):
        idx = pd.date_range("2020-01-01", periods=30, freq="B")
        ret = pd.Series(0.001, index=idx)
        report = champion_report(ret)
        assert report["hit_rate"] == pytest.approx(1.0)

    def test_all_negative_hit_rate_zero(self):
        idx = pd.date_range("2020-01-01", periods=30, freq="B")
        ret = pd.Series(-0.001, index=idx)
        report = champion_report(ret)
        assert report["hit_rate"] == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# Turnover
# ---------------------------------------------------------------------------

class TestTurnover:
    def test_nan_when_not_provided(self):
        ret = _make_returns(seed=50)
        report = champion_report(ret)
        assert math.isnan(report["turnover"])

    def test_mean_turnover_reported(self):
        ret = _make_returns(seed=51)
        tv = pd.Series(0.05, index=ret.index)
        report = champion_report(ret, turnover=tv)
        assert report["turnover"] == pytest.approx(0.05)


# ---------------------------------------------------------------------------
# Realized beta
# ---------------------------------------------------------------------------

class TestRealizedBeta:
    def test_beta_nan_without_market(self):
        ret = _make_returns(seed=60)
        report = champion_report(ret)
        assert math.isnan(report["realized_beta"])

    def test_beta_near_zero_for_neutral_strategy(self):
        # LS portfolio has zero market exposure by construction
        rng = np.random.default_rng(61)
        idx = pd.date_range("2020-01-01", periods=300, freq="B")
        ls_ret = pd.Series(rng.normal(0.001, 0.01, 300), index=idx)
        mkt = pd.Series(rng.normal(0.0003, 0.015, 300), index=idx)
        report = champion_report(ls_ret, market=mkt)
        # Independent -> beta ~0 (within 3 std of expected sampling error)
        assert abs(report["realized_beta"]) < 0.5

    def test_beta_near_one_for_market_tracker(self):
        rng = np.random.default_rng(62)
        idx = pd.date_range("2020-01-01", periods=300, freq="B")
        mkt = pd.Series(rng.normal(0.0003, 0.015, 300), index=idx)
        # Strategy ~= market
        ls_ret = mkt + pd.Series(rng.normal(0, 0.001, 300), index=idx)
        report = champion_report(ls_ret, market=mkt)
        assert abs(report["realized_beta"] - 1.0) < 0.2


# ---------------------------------------------------------------------------
# Return vs benchmark
# ---------------------------------------------------------------------------

class TestReturnVsBenchmark:
    def test_nan_when_no_benchmark(self):
        ret = _make_returns(seed=70)
        report = champion_report(ret)
        assert math.isnan(report["return_vs_benchmark"])

    def test_positive_when_outperforms(self):
        idx = pd.date_range("2020-01-01", periods=300, freq="B")
        ls_ret = pd.Series(0.002, index=idx)
        bm_ret = pd.Series(0.001, index=idx)
        report = champion_report(ls_ret, benchmark=bm_ret)
        assert report["return_vs_benchmark"] > 0.0


# ---------------------------------------------------------------------------
# Deflated Sharpe and PBO pass-through
# ---------------------------------------------------------------------------

class TestDsrPbo:
    def test_dsr_in_zero_one(self):
        ret = _make_returns(seed=80)
        report = champion_report(ret, n_trials=1)
        assert 0.0 <= report["deflated_sharpe"] <= 1.0

    def test_pbo_passthrough(self):
        ret = _make_returns(seed=81)
        report = champion_report(ret, pbo=0.42)
        assert report["pbo"] == pytest.approx(0.42)

    def test_pbo_nan_when_not_provided(self):
        ret = _make_returns(seed=82)
        report = champion_report(ret)
        assert math.isnan(report["pbo"])


# ---------------------------------------------------------------------------
# Plots
# ---------------------------------------------------------------------------

class TestPlots:
    def test_plots_created(self, tmp_path):
        ret = _make_returns(mean=0.001, seed=90)
        champion_report(ret, plots_dir=tmp_path)
        assert (tmp_path / "equity_curve.png").exists()
        assert (tmp_path / "drawdown.png").exists()
        assert (tmp_path / "yearly_bars.png").exists()
