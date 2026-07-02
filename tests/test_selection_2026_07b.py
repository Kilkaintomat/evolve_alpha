"""Audit-fix machinery of 2026-07-02: V1/V2 split, IC-stability gate, clustering,
FDR, effective trials, book-aware selection series, tuner hysteresis."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_research import pool
from foundation.splits import V1_END, V2_START, VAL_END, VAL_START
from foundation.tz_walkforward import TUNE_GRID, selection_series


class TestSplits:
    def test_v1_v2_partition_val(self):
        assert VAL_START < V1_END < V2_START <= VAL_END
        assert (V2_START - V1_END).days == 1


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
        assert TUNE_GRID["top_k"] == (10, 20, 30)
