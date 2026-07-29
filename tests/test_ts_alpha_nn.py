"""Tests for ts_alpha.nn_model: learnability, determinism, NaN conventions."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ts_alpha.nn_model import (  # noqa: E402
    LOOKBACK, _Scaler, build_sequences, fit_nn_window, score_nn,
)


def _toy(n=420, f=8, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2018-01-01", periods=n)
    y = pd.Series(rng.choice([-1.0, 0.0, 1.0], size=n), index=idx)
    X = pd.DataFrame(rng.normal(size=(n, f)), index=idx,
                     columns=[f"f{i}" for i in range(f)])
    X["f0"] = y.values + 0.05 * rng.normal(size=n)   # label revealed in f0
    return X, y


@pytest.fixture(scope="module")
def fitted_oracle():
    X, y = _toy()
    tr, val = X.index[:300], X.index[300:380]
    fitted = fit_nn_window("gru", X, tr, y.loc[tr], val, y.loc[val],
                           seed=7)
    return X, y, val, fitted


class TestLearnability:
    def test_oracle_feature_learned(self, fitted_oracle):
        X, y, val, fitted = fitted_oracle
        m = score_nn(fitted, X, val)
        picked = np.sign(m[np.abs(m) > 0.2])
        hits = (picked == y.loc[picked.index]).mean()
        assert hits > 0.8, f"oracle accuracy {hits:.2f}"

    def test_scores_bounded(self, fitted_oracle):
        X, _, val, fitted = fitted_oracle
        m = score_nn(fitted, X, val)
        assert m.abs().max() <= 1.0 + 1e-6


class TestDeterminism:
    @pytest.mark.parametrize("kind", ["lstm", "gru", "alstm"])
    def test_same_seed_same_scores(self, kind):
        X, y = _toy(n=260)
        tr, val = X.index[:180], X.index[180:230]
        out = []
        for _ in range(2):
            fitted = fit_nn_window(kind, X, tr, y.loc[tr], val, y.loc[val],
                                   seed=11)
            out.append(score_nn(fitted, X, val).values)
        np.testing.assert_allclose(out[0], out[1])


class TestConventions:
    def test_degenerate_labels_return_none(self):
        X, y = _toy(n=260)
        y[:] = 1.0
        tr, val = X.index[:180], X.index[180:230]
        assert fit_nn_window("lstm", X, tr, y.loc[tr], val, y.loc[val],
                             seed=1) is None

    def test_all_nan_row_scores_nan(self):
        X, y = _toy(n=260)
        tr, val = X.index[:180], X.index[180:230]
        X.loc[val[3]] = np.nan
        fitted = fit_nn_window("gru", X, tr, y.loc[tr], val, y.loc[val],
                               seed=3)
        m = score_nn(fitted, X, val)
        assert np.isnan(m.iloc[3]) and m.drop(val[3]).notna().all()

    def test_sequences_shape_and_padding(self):
        X, _ = _toy(n=60)
        scaler = _Scaler(X.values)
        seq = build_sequences(X, X.index[:2], scaler)
        assert seq.shape == (2, LOOKBACK, X.shape[1])
        # first row has no history: all but the last position are pad zeros
        assert bool((seq[0, :-1] == 0).all())

    def test_nan_features_dont_poison(self):
        X, y = _toy(n=260)
        X.iloc[::3, 2] = np.nan
        X["f5"] = np.nan                       # never observed feature
        tr, val = X.index[:180], X.index[180:230]
        fitted = fit_nn_window("lstm", X, tr, y.loc[tr], val, y.loc[val],
                               seed=5)
        m = score_nn(fitted, X, val)
        assert np.isfinite(m.values).all()
