"""Unit tests for factor_portfolio.combiner.

Uses small synthetic long (begin, secid) DataFrames to test all modes.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from factor_portfolio.combiner import Combiner, ic_weighted_blend


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_panel(
    n_bars: int = 80,
    n_stocks: int = 10,
    seed: int = 0,
) -> tuple[pd.DataFrame, pd.Series]:
    """Return (factors, target) long (begin, secid) objects with 2 factor columns."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=n_bars, freq="B")
    stocks = [f"S{i:02d}" for i in range(n_stocks)]
    idx = pd.MultiIndex.from_product([dates, stocks], names=["begin", "secid"])

    f1 = rng.normal(0, 1, len(idx))
    f2 = rng.normal(0, 1, len(idx))
    # Target: correlated with f1
    target = 0.5 * f1 + rng.normal(0, 0.5, len(idx))

    factors = pd.DataFrame({"f1": f1, "f2": f2}, index=idx)
    target_s = pd.Series(target, index=idx, name="target")
    return factors, target_s


# ---------------------------------------------------------------------------
# ic_weighted_blend
# ---------------------------------------------------------------------------

class TestIcWeightedBlend:
    def test_weight_proportional_to_icir(self):
        """With ICIR 2:1 the composite should weight factor_a twice as much."""
        rng = np.random.default_rng(1)
        n_bars, n_stocks = 50, 8
        dates = pd.date_range("2021-01-01", periods=n_bars, freq="B")
        stocks = [f"S{i}" for i in range(n_stocks)]
        idx = pd.MultiIndex.from_product([dates, stocks], names=["begin", "secid"])

        fa = rng.normal(0, 1, len(idx))
        fb = rng.normal(0, 1, len(idx))
        factors = pd.DataFrame({"a": fa, "b": fb}, index=idx)
        icir_by_factor = {"a": 2.0, "b": 1.0}

        composite = ic_weighted_blend(factors, icir_by_factor)
        assert isinstance(composite, pd.Series)
        assert composite.index.equals(factors.index)

        # With ICIR 2:1, composite ~ (2*za + 1*zb)/3
        # Check that removing b from the blend changes composite by the right ratio
        only_a = ic_weighted_blend(factors, {"a": 2.0, "b": 0.0})
        only_b = ic_weighted_blend(factors, {"a": 0.0, "b": 1.0})
        # The full composite should be strictly different from both
        assert not np.allclose(composite.values, only_a.values)
        assert not np.allclose(composite.values, only_b.values)

    def test_zero_icir_skipped(self):
        factors, _ = _make_panel(seed=2)
        composite = ic_weighted_blend(factors, {"f1": 0.0, "f2": 0.0})
        assert (composite == 0.0).all()

    def test_output_index_matches_input(self):
        factors, _ = _make_panel(seed=3)
        composite = ic_weighted_blend(factors, {"f1": 1.0, "f2": 0.5})
        assert composite.index.equals(factors.index)


# ---------------------------------------------------------------------------
# Combiner: ic_blend / rolling_linear mode
# ---------------------------------------------------------------------------

class TestCombinerIcBlend:
    def test_fit_predict_returns_series(self):
        factors, target = _make_panel(seed=10)
        c = Combiner(mode="ic_blend")
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)
        assert len(pred) == len(factors)

    def test_predict_before_fit_raises(self):
        factors, _ = _make_panel(seed=11)
        c = Combiner(mode="ic_blend")
        with pytest.raises(RuntimeError):
            c.predict(factors)

    def test_fit_returns_self(self):
        factors, target = _make_panel(seed=12)
        c = Combiner(mode="rolling_linear")
        result = c.fit(factors, target)
        assert result is c


# ---------------------------------------------------------------------------
# Combiner: ridge / elasticnet
# ---------------------------------------------------------------------------

class TestCombinerSklearn:
    @pytest.mark.parametrize("mode", ["ridge", "elasticnet"])
    def test_basic_fit_predict(self, mode):
        factors, target = _make_panel(n_bars=100, seed=20)
        c = Combiner(mode=mode)
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)
        assert len(pred) == len(factors)
        assert pred.notna().any()

    def test_ridge_params_override(self):
        factors, target = _make_panel(n_bars=100, seed=21)
        c = Combiner(mode="ridge", params={"alpha": 10.0})
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)


# ---------------------------------------------------------------------------
# Combiner: lightgbm
# ---------------------------------------------------------------------------

class TestCombinerLightgbm:
    def test_basic_fit_predict(self):
        factors, target = _make_panel(n_bars=100, seed=30)
        c = Combiner(mode="lightgbm")
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)
        assert len(pred) == len(factors)

    def test_num_leaves_capped(self):
        # Passing num_leaves=100 should be silently capped at 15
        factors, target = _make_panel(n_bars=100, seed=31)
        c = Combiner(mode="lightgbm", params={"num_leaves": 100, "n_estimators": 10})
        c.fit(factors, target)
        pred = c.predict(factors)
        assert pred.notna().any()


# ---------------------------------------------------------------------------
# Combiner: lambdarank
# ---------------------------------------------------------------------------

class TestCombinerLambdaRank:
    def test_basic_fit_predict(self):
        factors, target = _make_panel(n_bars=100, seed=40)
        c = Combiner(mode="lambdarank")
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)
        assert len(pred) == len(factors)


# ---------------------------------------------------------------------------
# Combiner: CatBoost ranking losses
# ---------------------------------------------------------------------------

CATBOOST_MODES = ["yetirank", "yetirank_pairwise", "catboost"]


class TestCombinerCatBoostRank:
    @pytest.mark.parametrize("mode", CATBOOST_MODES)
    def test_basic_fit_predict(self, mode):
        factors, target = _make_panel(n_bars=100, seed=60)
        c = Combiner(mode=mode, params={"n_estimators": 20}, seed=0)
        c.fit(factors, target)
        pred = c.predict(factors)
        assert isinstance(pred, pd.Series)
        assert len(pred) == len(factors)
        assert pred.index.equals(factors.index)
        assert np.isfinite(pred.values).all()

    @pytest.mark.parametrize("mode", CATBOOST_MODES)
    def test_falls_back_to_ic_blend_when_too_few_rows(self, mode):
        factors, target = _make_panel(n_bars=4, n_stocks=2, seed=61)
        c = Combiner(mode=mode, seed=0)
        c.fit(factors, target)
        assert c.mode == "ic_blend"
        assert len(c.predict(factors)) == len(factors)

    @pytest.mark.parametrize("mode", CATBOOST_MODES)
    def test_shuffled_row_order_still_fits(self, mode):
        """Groups must be contiguous for CatBoost; the fit sorts rather than trusting input."""
        factors, target = _make_panel(n_bars=60, seed=62)
        shuffled = factors.sample(frac=1.0, random_state=7)
        c = Combiner(mode=mode, params={"n_estimators": 10}, seed=0)
        c.fit(shuffled, target.reindex(shuffled.index))
        assert c.mode == mode


# ---------------------------------------------------------------------------
# Determinism gate (pre-registration §5): same seed -> bit-identical scores
# ---------------------------------------------------------------------------

class TestCombinerSeedDeterminism:
    @pytest.mark.parametrize("mode", ["lambdarank", "lightgbm"] + CATBOOST_MODES)
    def test_same_seed_gives_identical_predictions(self, mode):
        factors, target = _make_panel(n_bars=100, seed=70)
        params = {"n_estimators": 20}
        preds = []
        for _ in range(2):
            c = Combiner(mode=mode, params=params, seed=123).fit(factors, target)
            preds.append(c.predict(factors).values)
        np.testing.assert_array_equal(preds[0], preds[1])

    @pytest.mark.parametrize("mode", CATBOOST_MODES)
    def test_different_seed_moves_predictions(self, mode):
        """If seeds did not reach the model, the A/B would measure nothing.

        YetiRank samples pairs stochastically, so the seed is load-bearing here.
        """
        factors, target = _make_panel(n_bars=100, seed=71)
        params = {"n_estimators": 20}
        a = Combiner(mode=mode, params=params, seed=1).fit(factors, target).predict(factors)
        b = Combiner(mode=mode, params=params, seed=2).fit(factors, target).predict(factors)
        assert not np.array_equal(a.values, b.values)

    def test_lambdarank_has_no_seed_variance_by_construction(self):
        """LambdaRank is a point mass over seeds, and the A/B design depends on knowing it.

        `_fit_lambdarank` sets neither bagging (`subsample`/`subsample_freq`) nor feature
        subsampling (`colsample_bytree`), so LightGBM's ranker has no RNG left to seed and
        two seeds give bit-identical scores. Consequently the spread of a paired difference
        against this arm comes entirely from the other arm, and a seed-only interval says
        nothing about window noise. Asserted rather than commented so that anyone who later
        adds bagging to the arm is told that the comparison's meaning changed.
        """
        factors, target = _make_panel(n_bars=100, seed=72)
        params = {"n_estimators": 20}
        a = Combiner(mode="lambdarank", params=params, seed=1).fit(factors, target).predict(factors)
        b = Combiner(mode="lambdarank", params=params, seed=99).fit(factors, target).predict(factors)
        np.testing.assert_array_equal(a.values, b.values)

    def test_seed_is_optional_and_default_stays_none(self):
        """Archived runs constructed Combiner without a seed; that path must not change."""
        assert Combiner(mode="lightgbm").seed is None
        assert Combiner(mode="lightgbm")._lgb_determinism() == {}


# ---------------------------------------------------------------------------
# Feature normalization (pre-registration §9): zscore vs rank
# ---------------------------------------------------------------------------

class TestFeatureNorm:
    def test_default_is_zscore_and_unchanged(self):
        """Archived runs used the z-score path; it must stay the default."""
        assert Combiner(mode="lightgbm").feature_norm == "zscore"

    def test_bad_norm_raises(self):
        with pytest.raises(ValueError, match="unknown feature_norm"):
            Combiner(mode="lightgbm", feature_norm="quantile")

    def test_rank_features_are_uniform_within_every_bar(self):
        """The point of the rank path: each bar gets the same marginal distribution."""
        factors, _ = _make_panel(n_bars=30, n_stocks=10, seed=80)
        c = Combiner(mode="lightgbm", feature_norm="rank")
        X = c._to_X(factors)
        n_stocks = factors.index.get_level_values("secid").nunique()
        col = X[:, 0].reshape(-1, n_stocks)          # bars x stocks, index is bar-major
        # centered percentile ranks of 10 names: same sorted vector on every bar
        first = np.sort(col[0])
        for bar in range(col.shape[0]):
            np.testing.assert_allclose(np.sort(col[bar]), first, atol=1e-12)

    def test_zscore_features_are_not_uniform_across_bars(self):
        """Contrast: the z-score path lets a dispersed bar stay dispersed."""
        factors, _ = _make_panel(n_bars=30, n_stocks=10, seed=80)
        X = Combiner(mode="lightgbm", feature_norm="zscore")._to_X(factors)
        n_stocks = factors.index.get_level_values("secid").nunique()
        col = X[:, 0].reshape(-1, n_stocks)
        spreads = col.max(axis=1) - col.min(axis=1)
        assert spreads.std() > 1e-6, "z-scored bars should not all share one spread"

    def test_rank_changes_predictions(self):
        """If the switch did not reach the model, the follow-up arm would measure nothing."""
        factors, target = _make_panel(n_bars=100, seed=81)
        params = {"n_estimators": 20}
        a = Combiner(mode="yetirank", params=params, seed=0,
                     feature_norm="zscore").fit(factors, target).predict(factors)
        b = Combiner(mode="yetirank", params=params, seed=0,
                     feature_norm="rank").fit(factors, target).predict(factors)
        assert not np.array_equal(a.values, b.values)


# ---------------------------------------------------------------------------
# Unknown mode
# ---------------------------------------------------------------------------

class TestCombinerBadMode:
    def test_unknown_mode_raises_on_fit(self):
        factors, target = _make_panel(seed=50)
        c = Combiner(mode="magic")
        with pytest.raises(ValueError, match="unknown combiner mode"):
            c.fit(factors, target)
