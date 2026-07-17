"""Regression tests for the stage-2 stat-tests audit (AUD-01, 2026-07-17).

Encodes the properties established by docs/stat_tests_audit_2026-07-17.md:
RUONIA-excess invariance of the IC gate battery, deflated-Sharpe monotonicity,
PBO bounds/null behaviour, Newey-West conservatism on autocorrelated IC series,
fail-closed gates on garbage metric cards, and the selection-series identity
for a fully invested long book. All inputs are small and synthetic.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from factor_research.ic_metrics import ic_series
from factor_research.pool import (
    cross_span_ic_stability,
    deflated_sharpe,
    fit_consistency_gate,
    ic_tstat_nw,
    ic_tstat_of,
    pbo_cscv,
)
from foundation.market_series import ic_target, ruonia_daily_rate
from foundation.tz_walkforward import selection_series


def _toy_panel(n_days: int = 260, n_names: int = 12, seed: int = 17):
    """Synthetic MultiIndex panel with ret / mkt_ret / a time-varying ruonia column."""
    names = [f"S{i}" for i in range(n_names)]
    dates = pd.bdate_range("2021-01-04", periods=n_days)
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.0, 0.015, size=(n_days, n_names))
    rows = []
    for i, d in enumerate(dates):
        for j, s in enumerate(names):
            rows.append({"begin": d, "secid": s, "ret": rets[i, j],
                         "mkt_ret": rets[i].mean(),
                         "ruonia": 16.0 + 2.0 * math.sin(i / 20)})
    panel = pd.DataFrame(rows).set_index(["begin", "secid"])
    ret_wide = panel["ret"].unstack("secid")
    factor = pd.DataFrame(rng.normal(size=ret_wide.shape),
                          index=ret_wide.index, columns=ret_wide.columns)
    return panel, ret_wide, factor


class TestRuoniaExcessTarget:
    def test_ruonia_excess_rank_ic_invariant(self, monkeypatch):
        """Spearman-IC series is pointwise identical to the raw-return mode:
        within-day ranks are invariant to a per-day constant shift."""
        monkeypatch.setenv("ALPHA_TARGET_MODE", "ruonia_excess")
        panel, ret_wide, factor = _toy_panel()
        fwd_ruo = ic_target(ret_wide, panel).shift(-2)
        fwd_raw = ret_wide.shift(-2)
        ic_ruo = ic_series(factor, fwd_ruo, method="spearman")
        ic_raw = ic_series(factor, fwd_raw, method="spearman")
        pd.testing.assert_series_equal(ic_ruo, ic_raw, atol=1e-12, rtol=0.0)

    def test_ruonia_excess_pearson_shifts(self, monkeypatch):
        """Proof the shift is actually applied — with the audit's corrected finding.

        The plan expected the cross-sectional Pearson-IC to differ from the raw
        mode; the audit (docs/stat_tests_audit_2026-07-17.md, item 1) showed it
        is ALSO invariant, because _xs_corr demeans within each bar and a
        per-day constant cancels exactly. What shifts is the LEVEL family:
        the target values themselves (by exactly the daily rate) and per-name
        time-series means. Both facts are pinned here.
        """
        monkeypatch.setenv("ALPHA_TARGET_MODE", "ruonia_excess")
        panel, ret_wide, factor = _toy_panel()
        target = ic_target(ret_wide, panel)
        rate = ruonia_daily_rate(panel)

        # 1) the shift is applied: raw - target == daily rate, exactly, and it is > 0
        diff = (ret_wide - target).sub(rate, axis=0)
        assert float(diff.abs().max().max()) < 1e-15
        assert float(rate.iloc[1:].min()) > 0.0

        # 2) level statistics shift: per-name time-series means move by mean(rate)
        ts_shift = float((ret_wide.mean() - target.mean()).mean())
        assert abs(ts_shift - float(rate.mean())) < 1e-12

        # 3) corrected audit finding: cross-sectional Pearson-IC is invariant too
        ic_pe_ruo = ic_series(factor, target.shift(-2), method="pearson")
        ic_pe_raw = ic_series(factor, ret_wide.shift(-2), method="pearson")
        assert float((ic_pe_ruo - ic_pe_raw).abs().max()) <= 1e-12


class TestDeflatedSharpe:
    def test_dsr_monotone_in_trials(self):
        rng = np.random.default_rng(11)
        rets = rng.normal(0.0008, 0.01, 750)   # positive-Sharpe series
        assert deflated_sharpe(rets, n_trials=1) >= deflated_sharpe(rets, n_trials=50)


class TestPboCscv:
    def test_pbo_bounds_and_null(self):
        # iid noise, 500 x 8: PBO must sit in a wide central band (seed fixed)
        mat = np.random.default_rng(0).normal(0.0, 0.01, (500, 8))
        v = pbo_cscv(mat, n_blocks=16)
        assert 0.0 <= v <= 1.0
        assert 0.2 <= v <= 0.8, f"iid-null PBO {v:.3f} outside the wide band"
        # short series: blocks are auto-reduced, result stays finite and bounded
        short = np.random.default_rng(1).normal(0.0, 0.01, (100, 4))
        v_short = pbo_cscv(short, n_blocks=16)
        assert np.isfinite(v_short) and 0.0 <= v_short <= 1.0


class TestNeweyWest:
    def test_nw_tstat_below_iid_on_ar1(self):
        """On an AR(1) rho=0.5 series the HAC t-stat must be materially below
        the iid t-stat (the plain t over-rejects on autocorrelated IC series)."""
        rho, n = 0.5, 1000
        e = np.random.default_rng(3).normal(0.0, 0.05 * math.sqrt(1 - rho ** 2), n)
        x = np.zeros(n)
        x[0] = e[0]
        for t in range(1, n):
            x[t] = rho * x[t - 1] + e[t]
        s = x + 0.02
        assert ic_tstat_nw(s) < ic_tstat_of(s)


class TestFitConsistencyGate:
    def test_fit_consistency_gate_string_metrics(self):
        """Redis metric cards arrive stringified (gigaevo FetchMetrics); the gate
        must coerce numeric strings and fail closed on garbage (threat T-05-03)."""
        assert fit_consistency_gate({"calmar": "0.5"}) is True
        assert fit_consistency_gate({"calmar": "nan"}) is False
        assert fit_consistency_gate({}) is False
        assert fit_consistency_gate({}, min_calmar=float("-inf")) is True


class TestCrossSpanStability:
    def test_cross_span_fail_closed_and_anchor(self):
        rng = np.random.default_rng(5)
        val = pd.Series(0.03 + 0.05 * rng.standard_normal(750),
                        index=pd.bdate_range("2020-01-01", periods=750))
        # empty fit span fails closed with NaN diagnostics
        st = cross_span_ic_stability(pd.Series(dtype=float), val)
        assert st["stability_full_pass"] is False
        assert math.isnan(st["ic_year_sign_frac_full"])
        # sign anchored to the V1 direction: negative-through-fit factor fails
        fit = pd.Series(-0.03 + 0.05 * rng.standard_normal(1500),
                        index=pd.bdate_range("2014-01-01", periods=1500))
        st2 = cross_span_ic_stability(fit, val)
        assert st2["stability_full_pass"] is False
        assert st2["ic_year_sign_frac_full"] < 0.6


class TestSelectionSeriesTopkBook:
    def test_selection_series_fully_invested_book(self):
        """The new top-k simulator is fully invested (cash_frac ~ 0): the long-book
        selection series degenerates to ret - mkt exactly; subtracting a common
        per-day cash rate from two series leaves their correlation unchanged
        (the RUONIA benchmark does not enter the de-commonalization)."""
        rng = np.random.default_rng(8)
        n = 120
        idx = pd.bdate_range("2020-01-06", periods=n)
        daily = pd.DataFrame({"ret": rng.normal(0.001, 0.01, n),
                              "cash_frac": np.zeros(n)}, index=idx)
        mkt = pd.Series(rng.normal(0.0005, 0.012, n), index=idx)
        sel = selection_series(daily, mkt, "long")
        assert float((sel - (daily["ret"] - mkt)).abs().max()) < 1e-15

        a = rng.normal(0.001, 0.01, 500)
        b = 0.5 * a + rng.normal(0.0, 0.01, 500)
        rate = np.full(500, 16.0 / 100.0 / 365.0)
        c_raw = np.corrcoef(a, b)[0, 1]
        c_exc = np.corrcoef(a - rate, b - rate)[0, 1]
        assert abs(c_raw - c_exc) < 1e-12
