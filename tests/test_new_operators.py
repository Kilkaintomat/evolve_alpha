"""Unit tests for the operators added for the strengthened seed pool: TS_SKEW and TS_CORR."""
from __future__ import annotations

import numpy as np
import pandas as pd

from alpha_factors.helper import TS_SKEW, TS_CORR


def _wide(seed: int = 0, n_bars: int = 200, n_names: int = 6) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n_bars, freq="B")
    return pd.DataFrame(rng.standard_normal((n_bars, n_names)), index=idx,
                        columns=[f"S{i}" for i in range(n_names)])


def test_ts_skew_detects_sign():
    idx = pd.date_range("2015-01-01", periods=200, freq="B")
    rng = np.random.default_rng(1)
    df = pd.DataFrame({
        "R": rng.exponential(1.0, 200),          # right-skewed
        "L": -rng.exponential(1.0, 200),         # left-skewed
    }, index=idx)
    sk = TS_SKEW(df, 90).iloc[-1]
    assert sk["R"] > 0.3
    assert sk["L"] < -0.3


def test_ts_corr_is_elementwise():
    a = _wide(2)
    same = TS_CORR(a, a * 1.0, 30).iloc[-1]       # identical -> per-column corr = 1
    anti = TS_CORR(a, -a, 30).iloc[-1]            # negated -> corr = -1
    assert np.allclose(same.values, 1.0, atol=1e-6)
    assert np.allclose(anti.values, -1.0, atol=1e-6)
    # elementwise: output keeps the secid columns (not a pairwise matrix)
    assert list(TS_CORR(a, a, 30).columns) == list(a.columns)
