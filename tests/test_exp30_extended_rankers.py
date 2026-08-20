"""Tests for the exp30_extended_rankers walk-forward ranking study.

The study's claim rests on leakage discipline, not on model quality, so the tests target
the discipline: window geometry, target trimming, group contiguity, OOS-only writes,
determinism, loud failure instead of a silent fallback, top-3 tuning, dual-head parity and
conflict resolution, and the read-only status of the archived combiner race.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from factor_portfolio import wf_rankers as wf
from factor_portfolio.beta_neutral import simulate_beta_neutral
from factor_portfolio.dual_rank import (
    select_disjoint_sleeves,
    simulate_dual_rank_beta_neutral,
)

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "scripts" / "exp30_extended_rankers.py"
REPORT = ROOT / "scripts" / "exp30_extended_rankers_report.py"


def _load(path: Path, name: str):
    """Import a script by path (scripts/ is not a package)."""
    sys.path.insert(0, str(ROOT / "src"))
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = _load(RUNNER, "exp30_extended_rankers")
report = _load(REPORT, "exp30_extended_rankers_report")


# ---------------------------------------------------------------------------
# Synthetic fixtures
# ---------------------------------------------------------------------------

def _synthetic_cube(n_bars: int = 400, n_names: int = 12, n_factors: int = 4,
                    seed: int = 11):
    """A cube whose target is a noisy linear function of the first two factors."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n_bars)
    secids = [f"S{i:02d}" for i in range(n_names)]
    cube = rng.normal(0.0, 1.0, (n_bars, n_names, n_factors)).astype(np.float32)
    y = (0.004 * cube[:, :, 0] - 0.003 * cube[:, :, 1]
         + rng.normal(0.0, 0.004, (n_bars, n_names))).astype(np.float64)
    valid = np.ones((n_bars, n_names), dtype=bool)
    return cube, y, valid, dates, secids


# ---------------------------------------------------------------------------
# 1. Window geometry
# ---------------------------------------------------------------------------

class TestGeometry:
    def test_train_tune_oos_are_ordered_and_disjoint(self):
        geom = wf.WFGeometry()
        windows = wf.build_windows(1000, 300, geom)
        assert windows, "geometry produced no windows"
        for w in windows:
            tr_lo, tr_hi = w.train_slice
            tu_lo, tu_hi = w.tune_slice
            oos_lo, oos_hi = w.oos_slice
            assert tr_lo < tr_hi <= tu_lo < tu_hi <= oos_lo < oos_hi
            assert tr_hi - tr_lo == geom.train_bars - geom.skip
            assert tu_hi - tu_lo == geom.tune_bars - geom.skip

    def test_first_oos_block_opens_at_the_requested_bar(self):
        geom = wf.WFGeometry()
        windows = wf.build_windows(1000, 300, geom)
        assert windows[0].oos_slice[0] == 300

    def test_oos_blocks_tile_without_overlap(self):
        geom = wf.WFGeometry()
        windows = wf.build_windows(1000, 300, geom)
        coverage = np.zeros(1000, dtype=int)
        for w in windows:
            lo, hi = w.oos_slice
            coverage[lo:hi] += 1
        assert coverage.max() == 1, "a bar was predicted by two windows"

    def test_overlapping_step_is_refused(self):
        with pytest.raises(ValueError, match="overlap"):
            wf.WFGeometry(step=15, oos_bars=30)

    def test_skip_larger_than_a_block_is_refused(self):
        with pytest.raises(ValueError, match="no rows"):
            wf.WFGeometry(tune_bars=2, skip=2)

    def test_assert_disjoint_oos_catches_a_hand_built_overlap(self):
        good = wf.WFWindow(0, 0, 100, 130, 160, 2)
        bad = wf.WFWindow(1, 15, 115, 145, 175, 2)
        with pytest.raises(ValueError, match="overlapping"):
            wf.assert_disjoint_oos([good, bad])


# ---------------------------------------------------------------------------
# 2. Target trimming at the train/tune tails
# ---------------------------------------------------------------------------

class TestTargetTrimming:
    def test_trimmed_tail_rows_never_reach_the_fitting_blocks(self):
        cube, y, valid, _dates, _secids = _synthetic_cube()
        geom = wf.WFGeometry()
        w = wf.build_windows(len(y), 200, geom)[0]
        tr_lo, tr_hi = w.train_slice
        tu_lo, tu_hi = w.tune_slice
        # the last `skip` bars of each block are dropped, so the target of the last
        # kept bar still lands inside the block it was drawn from
        assert tr_hi == w.train_hi - geom.skip
        assert tu_hi == w.tune_hi - geom.skip
        _, _, t_tr = wf.flatten_valid(cube, y, valid, tr_lo, tr_hi)
        _, _, t_tu = wf.flatten_valid(cube, y, valid, tu_lo, tu_hi)
        assert t_tr.max() + tr_lo < w.train_hi - geom.skip
        assert t_tu.max() + tu_lo < w.tune_hi - geom.skip

    def test_a_target_defined_only_past_the_boundary_is_excluded(self):
        """Mark the trimmed tail as the ONLY valid rows: the block must come out empty."""
        cube, y, valid, _dates, _secids = _synthetic_cube()
        geom = wf.WFGeometry()
        w = wf.build_windows(len(y), 200, geom)[0]
        only_tail = np.zeros_like(valid)
        only_tail[w.train_hi - geom.skip:w.train_hi] = True
        X, yy, _ = wf.flatten_valid(cube, y, only_tail, *w.train_slice)
        assert len(X) == 0 and len(yy) == 0


# ---------------------------------------------------------------------------
# 3. Contiguous groups
# ---------------------------------------------------------------------------

class TestGroups:
    def test_flatten_valid_yields_contiguous_day_groups(self):
        cube, y, valid, _dates, _secids = _synthetic_cube()
        _, _, t_idx = wf.flatten_valid(cube, y, valid, 0, 40)
        group_id, sizes = wf.contiguous_group_ids(t_idx)
        assert np.all(np.diff(group_id) >= 0)
        assert sizes.sum() == len(t_idx)
        assert len(sizes) == len(np.unique(t_idx))

    def test_scrambled_day_index_is_refused(self):
        with pytest.raises(wf.RankerTrainingError, match="contiguous"):
            wf.contiguous_group_ids(np.array([0, 1, 0, 1]))

    def test_group_sizes_match_the_day_counts(self):
        t_idx = np.array([0, 0, 0, 1, 1, 5, 5, 5, 5])
        group_id, sizes = wf.contiguous_group_ids(t_idx)
        assert list(sizes) == [3, 2, 4]
        assert list(group_id) == [0, 0, 0, 1, 1, 2, 2, 2, 2]


# ---------------------------------------------------------------------------
# 4-5. OOS-only writes, no duplicate dates on concatenation
# ---------------------------------------------------------------------------

class TestOOSOnly:
    def _run_equal_rank(self, n_bars=400):
        cube, y, valid, dates, secids = _synthetic_cube(n_bars=n_bars)
        geom = wf.WFGeometry()
        windows = wf.build_windows(len(dates), 200, geom)
        oos = np.full((len(dates), len(secids)), np.nan)
        for w in windows:
            train = wf.flatten_valid(cube, y, valid, *w.train_slice)
            lo, hi = w.oos_slice
            X, mask = wf.flatten_all(cube, lo, hi)
            scores, _ = wf.equal_rank_scores(train[0], train[1], train[2], X)
            oos[lo:hi][mask] = scores
        return oos, windows, dates

    def test_predictions_live_only_inside_oos_blocks(self):
        oos, windows, dates = self._run_equal_rank()
        written = ~np.isnan(oos).all(axis=1)
        expected = np.zeros(len(dates), dtype=bool)
        for w in windows:
            lo, hi = w.oos_slice
            expected[lo:hi] = True
        np.testing.assert_array_equal(written, expected)

    def test_no_bar_is_written_twice(self):
        _, windows, dates = self._run_equal_rank()
        seen: set[int] = set()
        for w in windows:
            lo, hi = w.oos_slice
            block = set(range(lo, hi))
            assert not (block & seen), "OOS blocks overlap on concatenation"
            seen |= block
        frame = pd.DataFrame(index=dates[sorted(seen)])
        assert not frame.index.duplicated().any()

    def test_a_windows_own_fit_bars_are_never_written_by_that_window(self):
        """Attribute every written bar to the window that wrote it, then check it is OOS."""
        cube, y, valid, dates, secids = _synthetic_cube()
        geom = wf.WFGeometry()
        windows = wf.build_windows(len(dates), 200, geom)
        author = np.full(len(dates), -1, dtype=int)
        oos = np.full((len(dates), len(secids)), np.nan)
        for w in windows:
            train = wf.flatten_valid(cube, y, valid, *w.train_slice)
            lo, hi = w.oos_slice
            X, mask = wf.flatten_all(cube, lo, hi)
            scores, _ = wf.equal_rank_scores(train[0], train[1], train[2], X)
            oos[lo:hi][mask] = scores
            assert (author[lo:hi] == -1).all(), "window overwrote another window's bars"
            author[lo:hi] = w.index
        for w in windows:
            mine = np.flatnonzero(author == w.index)
            assert mine.min() >= w.tune_hi, "a window wrote inside its own train/tune"
            assert mine.max() < w.oos_hi


# ---------------------------------------------------------------------------
# 6. Determinism
# ---------------------------------------------------------------------------

class TestDeterminism:
    def test_seed_derivation_is_stable_and_kind_specific(self):
        assert wf.seed_for(42, "long_tune", 7) == wf.seed_for(42, "long_tune", 7)
        assert wf.seed_for(42, "long_tune", 7) != wf.seed_for(42, "short_tune", 7)
        assert wf.seed_for(42, "long_tune", 7) != wf.seed_for(43, "long_tune", 7)
        assert wf.seed_for(42, "long_tune", 7) != wf.seed_for(42, "long_tune", 8)

    def test_unknown_seed_kind_raises(self):
        with pytest.raises(KeyError):
            wf.seed_for(42, "no_such_kind", 0)

    def test_catboost_head_is_bit_identical_under_the_same_seed(self):
        cube, y, valid, _dates, _secids = _synthetic_cube(n_bars=200, seed=5)
        train = wf.flatten_valid(cube, y, valid, 0, 100)
        tune = wf.flatten_valid(cube, y, valid, 100, 130)
        predict_X, _ = wf.flatten_all(cube, 130, 160)
        params = {"depth": 3, "learning_rate": 0.1, "l2_leaf_reg": 1.0,
                  "random_strength": 1.0}
        runs = [wf.fit_predict_catboost_yetirank(
            params, train, tune, predict_X, seed=7, top_k=3, threads=1, iterations=30)
            for _ in range(2)]
        np.testing.assert_array_equal(runs[0].scores, runs[1].scores)

    def test_equal_rank_and_ic_blend_are_deterministic(self):
        cube, y, valid, _dates, _secids = _synthetic_cube(n_bars=200, seed=6)
        train = wf.flatten_valid(cube, y, valid, 0, 100)
        predict_X, _ = wf.flatten_all(cube, 130, 160)
        a, _ = wf.equal_rank_scores(train[0], train[1], train[2], predict_X)
        b, _ = wf.equal_rank_scores(train[0], train[1], train[2], predict_X)
        np.testing.assert_array_equal(a, b)
        c, _ = wf.ic_blend_scores(train[0], train[1], train[2], predict_X)
        d, _ = wf.ic_blend_scores(train[0], train[1], train[2], predict_X)
        np.testing.assert_array_equal(c, d)


# ---------------------------------------------------------------------------
# 7. Explicit failure instead of a silent fallback
# ---------------------------------------------------------------------------

class TestNoSilentFallback:
    def test_empty_training_block_raises_for_catboost(self):
        cube, y, valid, _dates, _secids = _synthetic_cube(n_bars=200)
        empty = (np.empty((0, cube.shape[2]), dtype=np.float32),
                 np.empty(0), np.empty(0, dtype=int))
        tune = wf.flatten_valid(cube, y, valid, 100, 130)
        predict_X, _ = wf.flatten_all(cube, 130, 160)
        with pytest.raises(wf.RankerTrainingError, match="empty block"):
            wf.fit_predict_catboost_yetirank(
                {"depth": 3, "learning_rate": 0.1, "l2_leaf_reg": 1.0,
                 "random_strength": 1.0},
                empty, tune, predict_X, seed=0, top_k=3)

    def test_empty_training_block_raises_for_lambdarank(self):
        cube, y, valid, _dates, _secids = _synthetic_cube(n_bars=200)
        empty = (np.empty((0, cube.shape[2]), dtype=np.float32),
                 np.empty(0), np.empty(0, dtype=int))
        tune = wf.flatten_valid(cube, y, valid, 100, 130)
        predict_X, _ = wf.flatten_all(cube, 130, 160)
        with pytest.raises(wf.RankerTrainingError, match="empty block"):
            wf.fit_predict_lambdarank(
                {"num_leaves": 7, "learning_rate": 0.1, "min_child_samples": 5,
                 "reg_lambda": 1.0},
                empty, tune, predict_X, seed=0, top_k=3)

    def test_broken_hyperparameters_raise_instead_of_returning_a_blend(self):
        cube, y, valid, _dates, _secids = _synthetic_cube(n_bars=200)
        train = wf.flatten_valid(cube, y, valid, 0, 100)
        tune = wf.flatten_valid(cube, y, valid, 100, 130)
        predict_X, _ = wf.flatten_all(cube, 130, 160)
        with pytest.raises(wf.RankerTrainingError):
            wf.fit_predict_catboost_yetirank(
                {"depth": -5, "learning_rate": 0.1, "l2_leaf_reg": 1.0,
                 "random_strength": 1.0},
                train, tune, predict_X, seed=0, top_k=3, iterations=10)

    def test_the_runner_re_raises_a_training_failure(self):
        """The arm loop records a diagnostic and dies; it must not move on to the next arm."""
        source = RUNNER.read_text()
        block = source.split("except wf.RankerTrainingError as exc:", 1)[1]
        block = block.split("\n\n", 1)[0]
        assert "error.json" in block, "no diagnostic is written on failure"
        assert block.rstrip().endswith("raise"), "the failure is swallowed"

    def test_the_runner_names_no_fallback_combiner(self):
        source = RUNNER.read_text()
        arm_block = source.split("if arm == \"equal_rank_wf\":", 1)[1].split(
            "record[\"seconds\"]", 1)[0]
        assert "Combiner(" not in arm_block
        assert "raise SystemExit" in arm_block, "an unknown arm must fail loudly"


# ---------------------------------------------------------------------------
# 8. Top-3 tuning objective
# ---------------------------------------------------------------------------

class TestTuningObjective:
    def test_top_tail_utility_reads_the_top_three_only(self):
        pred = np.array([5.0, 4.0, 3.0, 2.0, 1.0, 0.0])
        y = np.array([1.0, 1.0, 1.0, 9.0, 9.0, 9.0])
        t_idx = np.zeros(6, dtype=int)
        assert wf.top_tail_utility(pred, y, t_idx, 3) == pytest.approx(1.0)
        assert wf.top_tail_utility(pred, y, t_idx, 6) == pytest.approx(5.0)

    def test_top_bottom_spread_is_the_traded_spread(self):
        pred = np.array([5.0, 4.0, 3.0, 2.0, 1.0, 0.0])
        y = np.array([2.0, 2.0, 2.0, 0.0, 0.0, 0.0])
        t_idx = np.zeros(6, dtype=int)
        assert wf.top_bottom_spread(pred, y, t_idx, 3) == pytest.approx(2.0)

    def test_top_three_and_top_ten_disagree_on_the_same_prediction(self):
        """The reason the notebooks' top-10 objective is wrong for a k=3 book."""
        rng = np.random.default_rng(3)
        n_days, n_names = 40, 30
        t_idx = np.repeat(np.arange(n_days), n_names)
        pred = rng.normal(size=n_days * n_names)
        y = rng.normal(size=n_days * n_names)
        # make the very top of each day informative, the rest noise
        y[np.argsort(-pred)[:n_days]] += 5.0
        assert wf.top_tail_utility(pred, y, t_idx, 3) > wf.top_tail_utility(
            pred, y, t_idx, 10)

    def test_objective_averages_across_days_not_rows(self):
        pred = np.array([1.0, 0.0, 1.0, 0.0])
        y = np.array([10.0, 0.0, 2.0, 0.0])
        t_idx = np.array([0, 0, 1, 1])
        assert wf.top_tail_utility(pred, y, t_idx, 1) == pytest.approx(6.0)

    def test_days_with_too_few_names_are_dropped(self):
        pred = np.array([1.0, 0.0])
        y = np.array([1.0, 0.0])
        t_idx = np.zeros(2, dtype=int)
        assert np.isnan(wf.top_bottom_spread(pred, y, t_idx, 3))


# ---------------------------------------------------------------------------
# 8b. Degenerate bars: NaN by an explicit guard, never a 0/0 RuntimeWarning
# ---------------------------------------------------------------------------

class TestDegenerateBars:
    def _block(self, n_days=20, n_names=10, n_factors=3, dead_factor=0, seed=5):
        rng = np.random.default_rng(seed)
        X = rng.normal(size=(n_days * n_names, n_factors))
        X[:, dead_factor] = 0.0            # фактор без разброса: ранги постоянны
        y = rng.normal(scale=0.01, size=n_days * n_names)
        t_idx = np.repeat(np.arange(n_days), n_names)
        return X, y, t_idx

    def test_constant_factor_yields_nan_without_warning(self):
        X, y, t_idx = self._block()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            ics = wf.daily_rank_ic_matrix(X, y, t_idx)
        assert not [w for w in caught if "invalid value" in str(w.message)], (
            "a degenerate bar produced a 0/0 RuntimeWarning")
        assert np.isnan(ics[:, 0]).all(), "constant factor must have no IC"
        assert np.isfinite(ics[:, 1]).all(), "healthy factors must still be scored"

    def test_ic_blend_gives_a_dispersionless_factor_zero_weight(self):
        X, y, t_idx = self._block()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            weights = wf.ic_blend_weights(X, y, t_idx)
        assert not [w for w in caught if "invalid value" in str(w.message)]
        assert weights[0] == 0.0
        assert np.isfinite(weights).all()

    def test_equal_rank_signs_survive_a_dead_factor(self):
        X, y, t_idx = self._block()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            signs = wf.factor_ic_signs(X, y, t_idx)
        assert not [w for w in caught if "invalid value" in str(w.message)]
        assert set(np.unique(signs)) <= {-1.0, 1.0}

    def test_both_arms_read_the_same_ic(self):
        """The two non-learned arms must not compute 'daily rank IC' two different ways."""
        X, y, t_idx = self._block(dead_factor=2)
        ics = wf.daily_rank_ic_matrix(X, y, t_idx)
        signs = wf.factor_ic_signs(X, y, t_idx)
        for j in (0, 1):                       # у мёртвого фактора IC пуст, среднего нет
            column = ics[:, j]
            mean_ic = float(np.mean(column[np.isfinite(column)]))
            assert signs[j] == (1.0 if mean_ic >= 0 else -1.0)

    def test_ic_blend_matches_the_pandas_reference(self):
        """Equivalence with the straightforward pandas formulation, to float noise."""
        X, y, t_idx = self._block(n_days=25, n_names=12, n_factors=4, seed=8)
        reference = np.zeros(X.shape[1])
        for j in range(X.shape[1]):
            frame = pd.DataFrame({"d": t_idx, "p": X[:, j], "y": y})
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ics = frame.groupby("d", sort=True).apply(
                    lambda g: g["p"].rank().corr(g["y"].rank()) if len(g) > 4 else np.nan,
                    include_groups=False).to_numpy(dtype=float)
            if not np.isfinite(ics).any():
                continue
            mu = float(np.nanmean(ics))
            sd = float(np.nanstd(ics, ddof=1)) if np.isfinite(ics).sum() > 1 else 0.0
            reference[j] = mu / sd if sd > 1e-12 else 0.0
        total = float(np.abs(reference).sum())
        reference = reference / total if total > 1e-12 else reference
        np.testing.assert_allclose(wf.ic_blend_weights(X, y, t_idx), reference,
                                   rtol=1e-9, atol=1e-12)


# ---------------------------------------------------------------------------
# 9. Long / short relevance point in opposite directions
# ---------------------------------------------------------------------------

class TestDualRelevance:
    def test_relevance_of_the_two_heads_is_mirrored(self):
        y = np.array([0.03, 0.01, -0.01, -0.03, 0.03, 0.01, -0.01, -0.03])
        t_idx = np.array([0, 0, 0, 0, 1, 1, 1, 1])
        long_rel = wf.within_day_relevance(y, t_idx, +1.0)
        short_rel = wf.within_day_relevance(y, t_idx, -1.0)
        np.testing.assert_allclose(long_rel + short_rel, 1.0 + 1.0 / 4, atol=1e-12)
        assert np.argmax(long_rel[:4]) == 0
        assert np.argmax(short_rel[:4]) == 3

    def test_relevance_is_continuous_not_binned(self):
        y = np.linspace(-0.05, 0.05, 20)
        t_idx = np.zeros(20, dtype=int)
        rel = wf.within_day_relevance(y, t_idx)
        assert len(np.unique(rel)) == 20

    def test_short_head_objective_rewards_losers(self):
        pred = np.array([5.0, 4.0, 3.0, 2.0, 1.0, 0.0])
        y = np.array([-0.05, -0.04, -0.03, 0.03, 0.04, 0.05])
        t_idx = np.zeros(6, dtype=int)
        assert wf.top_tail_utility(pred, -y, t_idx, 3) > 0


# ---------------------------------------------------------------------------
# 10-12. Dual portfolio: parity, deterministic overlap, explicit top_k / n_drop
# ---------------------------------------------------------------------------

def _panel(n_bars: int = 400, n_names: int = 12) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(73)
    dates = pd.bdate_range("2020-01-01", periods=n_bars)
    names = [f"S{i:02d}" for i in range(n_names)]
    mkt = pd.Series(rng.normal(0.0, 0.007, n_bars), index=dates)
    betas = rng.uniform(0.5, 1.5, n_names)
    ret = pd.DataFrame(
        mkt.to_numpy()[:, None] * betas[None, :]
        + rng.normal(0.0, 0.006, (n_bars, n_names)), index=dates, columns=names)
    panel = pd.DataFrame({"ret": ret.stack(future_stack=True)})
    panel["close"] = 100.0
    panel["mkt_ret"] = np.repeat(mkt.to_numpy(), n_names)
    panel["ruonia"] = 0.0
    panel.index.names = ["begin", "secid"]
    return panel.sort_index(), ret


class TestDualPortfolio:
    def test_mirrored_heads_reproduce_the_single_score_book_at_k3n2(self):
        panel, ret = _panel()
        factor = ret.rolling(20, min_periods=10).mean()
        single = simulate_beta_neutral(factor, panel, sim_start=ret.index[160],
                                       top_k=3, n_drop=2)
        dual = simulate_dual_rank_beta_neutral(factor, -factor, panel,
                                               sim_start=ret.index[160],
                                               top_k=3, n_drop=2)
        pd.testing.assert_series_equal(single.net, dual.net)
        assert dual.metrics["top_k"] == 3.0 and dual.metrics["n_drop"] == 2.0

    def test_overlap_resolution_is_deterministic(self):
        rng = np.random.default_rng(19)
        long_row = rng.normal(size=20)
        short_row = long_row + rng.normal(scale=0.01, size=20)
        live = np.ones(20, dtype=bool)
        first = select_disjoint_sleeves(long_row, short_row, live, top_k=3)
        for _ in range(5):
            assert select_disjoint_sleeves(long_row, short_row, live, top_k=3) == first
        longs, shorts, _ = first
        assert not (longs & shorts)

    def test_runner_passes_top_k_and_n_drop_explicitly(self):
        source = RUNNER.read_text()
        call = source.split("simulate_dual_rank_beta_neutral(", 1)[1].split(")", 1)[0]
        assert "top_k=args.top_k" in call and "n_drop=args.n_drop" in call
        single = source.split("res = simulate_beta_neutral(", 1)[1].split(")", 1)[0]
        assert "top_k=args.top_k" in single and "n_drop=args.n_drop" in single

    def test_dual_metrics_carry_the_required_diagnostics(self):
        panel, ret = _panel()
        long_score = ret.rolling(20, min_periods=10).mean()
        short_score = ret.rolling(7, min_periods=4).std()
        res = simulate_dual_rank_beta_neutral(long_score, short_score, panel,
                                              sim_start=ret.index[160],
                                              top_k=3, n_drop=2)
        for key in ("raw_overlap_frac", "long_excess_ann", "short_excess_ann",
                    "realized_beta", "turnover_ann", "signal_retention",
                    "forced_exits", "unconverged_bars"):
            assert key in res.metrics


# ---------------------------------------------------------------------------
# 13. The archived race is read-only
# ---------------------------------------------------------------------------

class TestBaselineIsReadOnly:
    @pytest.mark.parametrize("name", ["b2_k3n2", "b2_k3n2_strong",
                                      "b2_k3n2_exp30_extended_base",
                                      "b2_k3n2_exp30_extended_strong"])
    def test_writing_into_a_frozen_directory_is_refused(self, name):
        target = ROOT / "experiments" / "holdout26_combiners" / name / "anything.json"
        with pytest.raises(SystemExit, match="замороженный каталог"):
            runner._assert_writable(target)

    def test_the_study_root_is_writable(self):
        target = (ROOT / "experiments" / "holdout26_combiners"
                  / "exp30_extended_rankers" / "base" / "x.json")
        assert runner._assert_writable(target) == target

    def test_report_never_writes_into_the_static_dirs(self):
        source = REPORT.read_text()
        for verb in ("to_csv(", "write_text(", "savefig("):
            for chunk in source.split(verb)[1:]:
                target = chunk.split(")", 1)[0]
                assert "STATIC_DIRS" not in target, f"report writes into {target}"

    @pytest.mark.skipif(not (ROOT / "experiments" / "holdout26_combiners"
                             / "b2_k3n2").is_dir(),
                        reason="archived combiner race not available")
    def test_report_loader_only_reads(self):
        static = report.STATIC_DIRS["base"]
        before = {p: (p.stat().st_mtime_ns, p.stat().st_size)
                  for p in sorted(static.rglob("*")) if p.is_file()}
        rows = report.load_static("base")
        after = {p: (p.stat().st_mtime_ns, p.stat().st_size)
                 for p in sorted(static.rglob("*")) if p.is_file()}
        assert rows, "nothing was loaded, so the check proves nothing"
        assert before == after, "the loader modified the archived race"


# ---------------------------------------------------------------------------
# 14. Bootstrap alignment
# ---------------------------------------------------------------------------

class TestBootstrap:
    def test_inner_join_drops_unmatched_days_instead_of_zero_filling(self):
        idx_a = pd.bdate_range("2025-01-01", periods=40)
        a = pd.Series(np.linspace(0.001, 0.002, 40), index=idx_a, name="a")
        b = pd.Series(np.linspace(0.001, 0.002, 35), index=idx_a[:35], name="b")
        joined = pd.concat([a, b], axis=1, join="inner").dropna()
        assert len(joined) == 35
        assert not (joined == 0.0).all().any()

    def test_report_bootstrap_uses_inner_join_and_no_fillna(self):
        source = REPORT.read_text()
        block = source.split("def paired_table", 1)[1].split("def ", 1)[0]
        assert 'join="inner"' in block
        assert "fillna(0" not in block

    def test_moving_block_bootstrap_is_deterministic(self):
        rng = np.random.default_rng(4)
        diff = rng.normal(0.0005, 0.01, 300)
        a = report.moving_block_bootstrap(diff)
        b = report.moving_block_bootstrap(diff)
        assert a == b
        assert a["block_len"] == report.BLOCK_LEN
        assert a["ci_low"] < a["mean"] < a["ci_high"]

    def test_bootstrap_detects_a_clearly_positive_difference(self):
        rng = np.random.default_rng(9)
        diff = rng.normal(0.002, 0.002, 400)
        out = report.moving_block_bootstrap(diff)
        assert out["ci_low"] > 0 and out["p_le_zero"] < 0.05

    def test_bootstrap_block_keeps_the_declared_length(self):
        diff = np.random.default_rng(1).normal(0.0, 0.01, 10)
        out = report.moving_block_bootstrap(diff)
        assert out["block_len"] == 10  # clipped to the sample, never longer


# ---------------------------------------------------------------------------
# 15-16. Resume / skip semantics and the dry run
# ---------------------------------------------------------------------------

class TestRunnerSemantics:
    def test_arms_and_dependencies_are_declared(self):
        assert runner.ARMS == (
            "equal_rank_wf", "ic_blend_wf", "lambdarank_wf", "catboost_yetirank_wf",
            "dual_catboost_yetirank_wf", "dual_catboost_yetirank_eq50_wf")
        assert runner.ARM_DEPENDENCIES["dual_catboost_yetirank_eq50_wf"] == (
            "dual_catboost_yetirank_wf", "equal_rank_wf")

    def test_unknown_arm_is_refused(self):
        with pytest.raises(SystemExit, match="неизвестная рука"):
            runner.main(["--arms", "magic", "--dry-run"])

    def test_unknown_window_is_refused(self):
        with pytest.raises(SystemExit, match="неизвестное окно"):
            runner.main(["--windows", "w1999", "--dry-run"])

    def test_defaults_match_the_frozen_protocol(self):
        args = runner.build_parser().parse_args([])
        assert (args.train_bars, args.tune_bars, args.oos_bars, args.step) == (
            100, 30, 30, 30)
        assert (args.top_k, args.n_drop, args.n_trials) == (3, 2, 8)
        assert args.threads == 1, "default must be single-threaded for reproducibility"
        assert args.seed == 42

    def test_existing_arm_json_is_skipped_without_force(self, tmp_path):
        """Skip is a plain file check, so a finished arm is never recomputed."""
        lib = tmp_path / "base"
        lib.mkdir()
        (lib / "equal_rank_wf.json").write_text("{}")
        assert (lib / "equal_rank_wf.json").is_file()
        source = RUNNER.read_text()
        assert 'res_path = lib_dir / f"{arm}.json"' in source
        assert "if res_path.is_file():" in source

    def test_force_touches_only_the_selected_arms(self):
        source = RUNNER.read_text()
        block = source.split("if args.force:", 1)[1].split("# --- вайды", 1)[0]
        assert "for arm in arms:" in block
        assert "_assert_writable(path).unlink()" in block
        assert "b2_k3n2" not in block

    def test_checkpoint_round_trips_partial_work(self, tmp_path):
        geom = wf.WFGeometry()
        heads = [np.full((50, 4), np.nan), np.full((50, 4), np.nan)]
        heads[0][:30] = 1.5
        heads[1][:30] = -1.5
        path = tmp_path / "arm.checkpoint.npz"
        wf.save_wf_checkpoint(path, heads, 10, geom)
        loaded, done, reason = wf.load_wf_checkpoint(path, 2, geom)
        assert reason == "resumed" and done == 10
        np.testing.assert_array_equal(loaded[0], heads[0])
        np.testing.assert_array_equal(loaded[1], heads[1])

    def test_checkpoint_of_another_geometry_is_refused(self, tmp_path):
        path = tmp_path / "arm.checkpoint.npz"
        wf.save_wf_checkpoint(path, [np.zeros((10, 2))], 3, wf.WFGeometry())
        loaded, done, reason = wf.load_wf_checkpoint(
            path, 1, wf.WFGeometry(train_bars=200))
        assert loaded is None and done == 0 and reason == "geometry_mismatch"

    def test_corrupt_checkpoint_is_refused_not_raised(self, tmp_path):
        path = tmp_path / "arm.checkpoint.npz"
        path.write_bytes(b"not an npz")
        loaded, done, reason = wf.load_wf_checkpoint(path, 1, wf.WFGeometry())
        assert loaded is None and done == 0 and reason.startswith("unreadable")

    def test_missing_checkpoint_reports_no_checkpoint(self, tmp_path):
        loaded, done, reason = wf.load_wf_checkpoint(
            tmp_path / "absent.npz", 1, wf.WFGeometry())
        assert loaded is None and done == 0 and reason == "no_checkpoint"

    def test_journal_is_pruned_to_the_checkpoint(self, tmp_path):
        path = tmp_path / "arm.jsonl"
        path.write_text("".join(json.dumps({"window": i}) + "\n" for i in range(12)))
        assert wf.prune_journal(path, 10) == 10
        kept = [json.loads(ln)["window"] for ln in path.read_text().splitlines()]
        assert kept == list(range(10)), "resumed windows would be journalled twice"

    def test_dry_run_never_reaches_a_model(self, monkeypatch):
        """Every trainer is replaced by a bomb; --dry-run must still return cleanly."""
        def _boom(*_a, **_k):
            raise AssertionError("dry-run trained a model")

        monkeypatch.setattr(wf, "fit_predict_catboost_yetirank", _boom)
        monkeypatch.setattr(wf, "fit_predict_lambdarank", _boom)
        monkeypatch.setattr(wf, "equal_rank_scores", _boom)
        monkeypatch.setattr(wf, "ic_blend_scores", _boom)
        monkeypatch.setattr(wf, "build_feature_cube", _boom)
        if not (ROOT / "data" / "panel_holdout_202603_202607" / "test.parquet").is_file():
            pytest.skip("holdout panel not available")
        before = sorted((ROOT / "experiments" / "holdout26_combiners").glob("**/*"))
        assert runner.main(["--exp", "22", "--library-tag", "base", "--dry-run"]) == 0
        after = sorted((ROOT / "experiments" / "holdout26_combiners").glob("**/*"))
        assert before == after, "--dry-run wrote something"

    def test_dry_run_plan_reports_the_expected_block_count(self):
        geom = wf.WFGeometry()
        dates = pd.bdate_range("2013-01-08", periods=3409)
        windows = wf.build_windows(len(dates), 250, geom)
        args = runner.build_parser().parse_args([])
        plan = runner.describe_plan(dates=dates, geom=geom, windows=windows,
                                    catalog={"a": {"sha256": "x"}},
                                    arms=list(runner.ARMS),
                                    win_names=list(runner.WINDOW_DEFS), args=args)
        assert plan["n_wf_blocks"] == len(windows)
        assert plan["oos_bars_covered"] == sum(hi - lo for lo, hi in
                                               (w.oos_slice for w in windows))
        assert plan["presentation_id"] == "exp30_extended_rankers"


# ---------------------------------------------------------------------------
# 17. Factor counts and fingerprints
# ---------------------------------------------------------------------------

class TestFactorCatalog:
    @pytest.mark.skipif(
        not (ROOT / "experiments" / "exp_22" / "selected").is_dir(),
        reason="experiments/exp_22/selected not available")
    def test_base_and_strong_hold_the_declared_factor_counts(self):
        base = runner._factor_catalog(ROOT / "experiments" / "exp_22" / "selected")
        strong = runner._factor_catalog(
            ROOT / "experiments" / "exp_22" / "selected_strong")
        assert len(base) == 347
        assert len(strong) == 263
        assert set(strong) <= set(base), "strong must be a subset of base"

    @pytest.mark.skipif(
        not (ROOT / "experiments" / "exp_22" / "selected").is_dir(),
        reason="experiments/exp_22/selected not available")
    def test_fingerprint_is_stable_and_set_specific(self):
        base = runner._factor_catalog(ROOT / "experiments" / "exp_22" / "selected")
        strong = runner._factor_catalog(
            ROOT / "experiments" / "exp_22" / "selected_strong")
        assert (runner._library_fingerprint(base)
                == runner._library_fingerprint(base))
        assert runner._library_fingerprint(base) != runner._library_fingerprint(strong)

    def test_catalog_of_an_empty_directory_is_refused(self, tmp_path):
        with pytest.raises(SystemExit, match="нет подкаталогов"):
            runner._factor_catalog(tmp_path)

    def test_catalog_hashes_the_factor_source(self, tmp_path):
        (tmp_path / "aaa").mkdir()
        (tmp_path / "aaa" / "factor.py").write_text("x = 1\n")
        first = runner._factor_catalog(tmp_path)
        (tmp_path / "aaa" / "factor.py").write_text("x = 2\n")
        second = runner._factor_catalog(tmp_path)
        assert first["aaa"]["sha256"] != second["aaa"]["sha256"]


# ---------------------------------------------------------------------------
# 18. Non-finite values are diagnosed, never fed to a model
# ---------------------------------------------------------------------------

class TestNonFinite:
    def _wides(self):
        dates = pd.bdate_range("2020-01-01", periods=60)
        secids = [f"S{i}" for i in range(8)]
        rng = np.random.default_rng(2)
        clean = pd.DataFrame(rng.normal(size=(60, 8)), index=dates, columns=secids)
        dirty = clean.copy()
        dirty.iloc[3, 0] = np.inf
        dirty.iloc[4, 1] = -np.inf
        dirty.iloc[5, 2] = np.nan
        fwd = pd.DataFrame(rng.normal(scale=0.01, size=(60, 8)), index=dates,
                           columns=secids)
        return {"clean": clean, "dirty": dirty}, fwd, dates, secids

    def test_infinities_are_counted_and_removed(self):
        wides, fwd, dates, secids = self._wides()
        cube = wf.build_feature_cube(wides, fwd, dates, secids)
        diag = cube.diagnostics
        assert diag["raw_posinf"] == 1
        assert diag["raw_neginf"] == 1
        assert diag["raw_nan"] == 1
        assert np.isfinite(cube.cube).all(), "a non-finite value reached the cube"

    def test_an_infinite_name_does_not_zero_the_whole_bar(self):
        wides, fwd, dates, secids = self._wides()
        cube = wf.build_feature_cube(wides, fwd, dates, secids)
        bar = cube.cube[3, :, 1]        # the "dirty" factor on the +inf bar
        assert np.count_nonzero(bar) >= len(secids) - 2, (
            "one infinite name wiped the cross-section")

    def test_the_infinite_cell_itself_is_neutral(self):
        wides, fwd, dates, secids = self._wides()
        cube = wf.build_feature_cube(wides, fwd, dates, secids)
        assert cube.cube[3, 0, 1] == 0.0
        assert cube.cube[4, 1, 1] == 0.0

    def test_feature_coverage_ignores_infinite_cells(self):
        dates = pd.bdate_range("2020-01-01", periods=5)
        secids = ["A", "B"]
        only_inf = pd.DataFrame([[np.inf, np.nan]] * 5, index=dates, columns=secids)
        fwd = pd.DataFrame(0.01, index=dates, columns=secids)
        cube = wf.build_feature_cube({"f": only_inf}, fwd, dates, secids)
        assert not cube.feat_any.any(), "an inf-only cell counted as covered"

    def test_diagnostics_name_the_offending_factors(self):
        wides, fwd, dates, secids = self._wides()
        cube = wf.build_feature_cube(wides, fwd, dates, secids)
        assert "dirty" in cube.diagnostics["factors_with_nonfinite"]
        assert "clean" not in cube.diagnostics["factors_with_nonfinite"]
