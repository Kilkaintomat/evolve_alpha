"""Audit-fix machinery of 2026-07-02: V1/V2 split, IC-stability gate, clustering,
FDR, effective trials, book-aware selection series, tuner hysteresis."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_research import pool
from foundation.splits import GATE_END, GATE_START, VAL_END, VAL_START
from foundation.tz_walkforward import TUNE_GRID, selection_series


class TestSplits:
    def test_gate_window_is_the_whole_val_span(self):
        # П-21 removed the combiner race, so VAL is no longer split into V1 and V2:
        # one window, one selection.
        assert GATE_START == VAL_START and GATE_END == VAL_END
        assert (VAL_END - VAL_START).days > 300


class TestICStability:
    def _ics(self, vals, start="2020-01-01"):
        idx = pd.bdate_range(start, periods=len(vals))
        return pd.Series(vals, index=idx)

    def test_stable_signal_passes(self):
        rng = np.random.default_rng(3)
        ics = self._ics(0.03 + 0.05 * rng.standard_normal(750))
        st = pool.ic_stability(ics)
        assert st["stability_pass"] and st["year_sign_frac"] == 1.0

    def test_sign_flipping_signal_fails(self):
        rng = np.random.default_rng(3)
        base = np.concatenate([np.full(250, 0.05), np.full(250, -0.05), np.full(250, 0.05)])
        ics = self._ics(base + 0.01 * rng.standard_normal(750))
        assert not pool.ic_stability(ics)["stability_pass"]

    def test_short_series_fails_closed(self):
        assert not pool.ic_stability(self._ics(np.full(50, 0.05)))["stability_pass"]


class TestClusterLibrary:
    def test_family_sends_one_representative(self):
        rng = np.random.default_rng(5)
        base = rng.standard_normal(500)
        other = rng.standard_normal(500)
        series = {"a": base, "b": base + 0.05 * rng.standard_normal(500),
                  "c": base + 0.05 * rng.standard_normal(500), "d": other}
        scores = {"a": 1.0, "b": 3.0, "c": 2.0, "d": 0.5}
        reps, assign = pool.cluster_library(series, scores, corr_cut=0.70)
        assert set(reps) == {"b", "d"}          # best of the family + the independent
        assert assign["a"] == assign["b"] == assign["c"] != assign["d"]

    def test_anticorrelated_names_share_cluster(self):
        rng = np.random.default_rng(6)
        base = rng.standard_normal(400)
        series = {"long": base, "short": -base, "noise": rng.standard_normal(400)}
        reps, assign = pool.cluster_library(series, {"long": 2.0, "short": 1.0, "noise": 0.1},
                                            corr_cut=0.70)
        assert assign["long"] == assign["short"]   # |corr| = 1 -> one bet, one slot
        assert len(reps) == 2


class TestFDR:
    def test_bh_adapts_to_battery(self):
        strong = {f"s{i}": 0.0001 for i in range(5)}
        weak = {f"w{i}": 0.30 for i in range(50)}
        keep = pool.bh_fdr(strong | weak, q=0.10)
        assert set(strong) <= keep
        assert len(keep & set(weak)) == 0          # p=0.3 fails at q=0.10 in a 55-battery

    def test_bh_step_up_is_liberal_with_uniformly_small_p(self):
        # BH admits ALL of a battery at p=0.04 when q*i/m reaches 0.10 — this is correct
        # FDR semantics; the stage-2 gate therefore ALSO keeps the t>=2.0 floor.
        keep = pool.bh_fdr({f"x{i}": 0.04 for i in range(55)}, q=0.10)
        assert len(keep) == 55

    def test_single_hypothesis(self):
        assert pool.bh_fdr({"a": 0.04}, q=0.10) == {"a"}
        assert pool.bh_fdr({"a": 0.5}, q=0.10) == set()


class TestEffectiveTrials:
    def test_clones_are_discounted(self):
        rng = np.random.default_rng(7)
        a = rng.standard_normal(600)
        clones = np.column_stack([a + 0.01 * rng.standard_normal(600) for _ in range(10)])
        assert pool.effective_trials(clones) < 2.0
        indep = rng.standard_normal((600, 10))
        assert pool.effective_trials(indep) > 7.0


class TestPairedDiffSE:
    def test_se_shrinks_with_length(self):
        rng = np.random.default_rng(8)
        d = 0.0001 + 0.01 * rng.standard_normal(1000)
        se_long = pool.paired_diff_se(d)
        se_short = pool.paired_diff_se(d[:200])
        assert 0 < se_long < se_short


class TestSelectionSeries:
    def _daily(self, n=100, cash=0.3):
        idx = pd.bdate_range("2020-01-06", periods=n)
        return pd.DataFrame({"ret": np.full(n, 0.001), "cash_frac": np.full(n, cash)},
                            index=idx)

    def test_long_book_subtracts_realized_beta(self):
        daily = self._daily(cash=0.3)
        mkt = pd.Series(0.002, index=daily.index)
        sel = selection_series(daily, mkt, "long")
        # invested fraction 0.7 -> subtract 0.7 * mkt
        assert np.allclose(sel.values, 0.001 - 0.7 * 0.002)

    def test_ls_book_uses_raw_returns(self):
        daily = self._daily()
        mkt = pd.Series(0.002, index=daily.index)
        sel = selection_series(daily, mkt, "long_short")
        assert np.allclose(sel.values, 0.001)


class TestTunerGridUnified:
    def test_single_grid_everywhere(self):
        from foundation.tz_walkforward import DEFAULT_GRID, FULL_GRID
        assert DEFAULT_GRID is TUNE_GRID and FULL_GRID is TUNE_GRID

    def test_book_size_is_fixed_at_ten(self):
        """No per-window search: the book is top_k=10, as the top-k/drop-n contour trades.

        Fixed 2026-07-28. A one-point grid also switches off the tuning branch in
        run_walkforward (len(combos) > 1), so every window trades the same book and the
        schedule column is constant. Measured on exp_20: the candidate order is preserved
        against the old three-arm tuner (Spearman +0.967 on calmar), the metric level drops
        (mean calmar +0.779 -> +0.693) and a candidate costs 0.5 s instead of 3.6 s."""
        assert TUNE_GRID["top_k"] == (10,)
        assert TUNE_GRID["threshold"] == (0.01,)


class TestFitConsistencyGate:
    """Registered deviation #10 (2026-07-03): cross-partition sanity gate.

    A candidate whose fit-span (2014-2019) book LOSES money is a regime bet on
    the V1 window, not an alpha; it must not be admissible however strong its
    V1 statistics are (observed: exp_7 269a3a21, V1 t_NW 4.27 with fit PnL -56%).
    The gate demands NOT-LOSING (calmar > 0), never strength: requiring symmetric
    strength would anti-select honest factors that grow into their edge
    (exp_8 aed26383, fit calmar +0.16, holdout +45.7%).
    """

    def test_losing_fit_span_fails(self):
        assert pool.fit_consistency_gate({"calmar": -0.20}) is False

    def test_marginally_profitable_fit_span_passes(self):
        assert pool.fit_consistency_gate({"calmar": 0.16}) is True

    def test_missing_or_nan_fit_metric_fails_closed(self):
        assert pool.fit_consistency_gate({}) is False
        assert pool.fit_consistency_gate({"calmar": float("nan")}) is False
        assert pool.fit_consistency_gate({"calmar": "n/a"}) is False

    def test_custom_floor(self):
        assert pool.fit_consistency_gate({"calmar": 0.16}, min_calmar=0.5) is False
        # -inf floor disables the gate for archives without metric cards
        assert pool.fit_consistency_gate({}, min_calmar=float("-inf")) is True

    def test_string_metric_values_coerced(self):
        # gigaevo FetchMetrics returns metric values as STRINGS (known gotcha)
        assert pool.fit_consistency_gate({"calmar": "1.19"}) is True
        assert pool.fit_consistency_gate({"calmar": "-0.20"}) is False


class TestCrossSpanICStability:
    """Deviation #10, level 2: IC sign consistency over fit+V1 (2014-2022), not V1 alone.

    Tests the predictive relation itself (IC), so it is immune to the book /
    monetization regime that contaminates the level-1 calmar gate.
    """

    def _ics(self, mean, n, start, seed):
        rng = np.random.default_rng(seed)
        idx = pd.bdate_range(start, periods=n)
        return pd.Series(mean + 0.05 * rng.standard_normal(n), index=idx)

    def test_v1_only_factor_fails_full_span(self):
        # negative IC through the 6 fit years, positive only in the 3 V1 years
        fit = self._ics(-0.02, 1500, "2014-01-01", seed=7)
        val = self._ics(+0.03, 750, "2020-01-01", seed=8)
        st = pool.cross_span_ic_stability(fit, val)
        assert st["stability_full_pass"] is False
        assert st["ic_year_sign_frac_full"] < 0.6

    def test_consistent_factor_passes_full_span(self):
        fit = self._ics(+0.03, 1500, "2014-01-01", seed=9)
        val = self._ics(+0.03, 750, "2020-01-01", seed=10)
        st = pool.cross_span_ic_stability(fit, val)
        assert st["stability_full_pass"] is True
        assert st["ic_year_sign_frac_full"] >= 0.6
        assert st["ic_tstat_nw_full"] > 3.0

    def test_empty_fit_span_fails_closed(self):
        val = self._ics(+0.03, 750, "2020-01-01", seed=11)
        st = pool.cross_span_ic_stability(pd.Series(dtype=float), val)
        assert st["stability_full_pass"] is False
