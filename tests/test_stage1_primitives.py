"""Stage-1 primitive tests: operators, the signal converter, and the IC metrics.

Uses tiny synthetic frames with known properties so each transform is checkable. The full
seam (validate on the real panel) is exercised by scripts/smoke_eval.py.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from alpha_factors.helper import RANK, TS_MEAN, DELTA, REGBETA
from foundation.signal_from_factor import factor_to_weights_wide
from factor_research.ic_metrics import residualize_returns, rank_ic, ic_tstat


def _wide(seed: int = 0, n_bars: int = 300, n_names: int = 10) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n_bars, freq="B")
    cols = [f"S{i}" for i in range(n_names)]
    return pd.DataFrame(rng.standard_normal((n_bars, n_names)) * 0.02, index=idx, columns=cols)


def test_rank_bounds_and_order():
    r = RANK(pd.Series([1.0, 3.0, 2.0], index=["a", "b", "c"]))
    assert r.between(0.0, 1.0).all()
    assert r["b"] > r["c"] > r["a"]


def test_ts_mean_is_trailing():
    df = _wide()
    assert np.isclose(TS_MEAN(df, 5).iloc[10, 0], df.iloc[6:11, 0].mean())


def test_delta_looks_back_only():
    df = _wide()
    assert np.isclose(DELTA(df, 3).iloc[10, 0], df.iloc[10, 0] - df.iloc[7, 0])


def test_regbeta_recovers_known_slope():
    mkt = _wide(1, n_names=1).iloc[:, 0]
    noise = np.random.default_rng(2).standard_normal(len(mkt)) * 1e-4
    y = pd.DataFrame({"S": 2.0 * mkt + noise})
    beta = REGBETA(y, mkt, 60)["S"].dropna()
    assert 1.7 < float(beta.iloc[-1]) < 2.3


def test_weights_dollar_neutral_and_l1():
    W = factor_to_weights_wide(_wide(3))
    assert float(W.sum(axis=1).abs().max()) < 1e-9          # sum w ~ 0
    l1 = W.abs().sum(axis=1)
    assert np.allclose(l1[l1 > 0], 1.0)                     # sum |w| = 1


def test_residualize_removes_market():
    idx = pd.date_range("2015-01-01", periods=300, freq="B")
    mkt = pd.Series(np.random.default_rng(4).standard_normal(300) * 0.01, index=idx)
    ret = pd.DataFrame({f"S{i}": (1.0 + 0.3 * i) * mkt for i in range(5)})
    resid = residualize_returns(ret, mkt, window_bars=60)
    assert float(resid.iloc[100:].abs().mean().mean()) < 1e-3   # r = beta*mkt exactly -> resid ~ 0


def test_rank_ic_sign():
    fwd = _wide(5)
    assert rank_ic(fwd, fwd) > 0.99
    assert rank_ic(-fwd, fwd) < -0.99


def test_ic_tstat_positive_for_predictive_factor():
    fwd = _wide(6)
    factor = fwd + _wide(7)         # predictive but noisy, so the per-bar IC varies (finite std)
    assert ic_tstat(factor, fwd) > 5.0
