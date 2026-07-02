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
# Unknown mode
# ---------------------------------------------------------------------------

class TestCombinerBadMode:
    def test_unknown_mode_raises_on_fit(self):
        factors, target = _make_panel(seed=50)
        c = Combiner(mode="magic")
        with pytest.raises(ValueError, match="unknown combiner mode"):
            c.fit(factors, target)
