"""Unit tests for the Alpha158/101/191 pool operators in `seed_pools.ops`.

One focused test per operator. For operators whose convention is easy to get wrong
(IMAX/IMIN vs HIGHDAY/LOWDAY, the SMA_CN recursion, the WMA_CN 0.9**i decay, the
SIGNEDPOWER sign rule) the expectation is hand-computed on a small deterministic array
rather than derived from the operator itself. Run under `PYTHONPATH=src`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from seed_pools.ops import (
    COUNT,
    COVARIANCE,
    GREATER,
    HIGHDAY,
    IMAX,
    IMIN,
    LESS,
    LOWDAY,
    PRODUCT,
    QUANTILE,
    REGRESI,
    RESI_T,
    RSQUARE_T,
    SIGNEDPOWER,
    SLOPE_T,
    SMA_CN,
    SUMIF,
    WMA_CN,
)


def _wide(seed: int = 0, n_bars: int = 200, n_names: int = 6) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n_bars, freq="B")
    return pd.DataFrame(rng.standard_normal((n_bars, n_names)), index=idx,
                        columns=[f"S{i}" for i in range(n_names)])


def _small(values: dict[str, list[float]], n_bars: int) -> pd.DataFrame:
    idx = pd.date_range("2015-01-01", periods=n_bars, freq="B")
    return pd.DataFrame(values, index=idx)


def test_covariance_matches_variance():
    a = _wide(2)
    cov_self = COVARIANCE(a, a, 30).iloc[-1]          # cov(a, a) == var(a)
    cov_neg = COVARIANCE(a, -a, 30).iloc[-1]          # cov(a, -a) == -var(a)
    var_ref = a.rolling(30, min_periods=15).var().iloc[-1]
    assert np.allclose(cov_self.values, var_ref.values, atol=1e-9)
    assert np.allclose(cov_neg.values, -var_ref.values, atol=1e-9)


def test_signedpower_preserves_sign():
    a = _wide(3)
    sp2 = SIGNEDPOWER(a, 2.0)                          # sign(x)*|x|**2 keeps the sign of x
    assert np.allclose(np.sign(sp2.values), np.sign(a.values))
    assert np.allclose(SIGNEDPOWER(a, 1.0).values, a.values, atol=1e-9)   # a == 1 -> identity


def test_product_rolling():
    ones = _small({"A": [1.0] * 10, "B": [1.0] * 10}, 10)
    assert np.allclose(PRODUCT(ones, 5).iloc[-1].values, 1.0)
    twos = _small({"A": [2.0] * 10, "B": [2.0] * 10}, 10)
    assert np.allclose(PRODUCT(twos, 3).iloc[-1].values, 8.0)             # 2*2*2


def test_slope_t_linear():
    t = np.arange(60, dtype=float)
    df = _small({"up": (0.5 * t).tolist(), "down": (-2.0 * t).tolist()}, 60)
    s = SLOPE_T(df, 30).iloc[-1]                       # slope of y = k*t equals k
    assert np.isclose(s["up"], 0.5, atol=1e-6)
    assert np.isclose(s["down"], -2.0, atol=1e-6)


def test_rsquare_t_perfect_line():
    t = np.arange(60, dtype=float)
    df = _small({"a": (3.0 * t + 1.0).tolist(), "b": (-1.5 * t + 2.0).tolist()}, 60)
    r2 = RSQUARE_T(df, 30).iloc[-1]                    # perfect line -> R^2 == 1
    assert np.allclose(r2.values, 1.0, atol=1e-9)


def test_resi_t_perfect_line_zero():
    t = np.arange(60, dtype=float)
    df = _small({"a": (3.0 * t + 1.0).tolist(), "b": (-1.5 * t + 2.0).tolist()}, 60)
    resid = RESI_T(df, 30).iloc[-1]                    # perfect line -> residual ~ 0
    assert np.allclose(resid.values, 0.0, atol=1e-6)


def test_quantile_median():
    a = _wide(4)
    q50 = QUANTILE(a, 30, 0.5).iloc[-1]               # q=0.5 == rolling median
    med = a.rolling(30, min_periods=15).median().iloc[-1]
    assert np.allclose(q50.values, med.values, atol=1e-9)


def test_greater_elementwise_and_scalar():
    a, b = _wide(5), _wide(6)
    assert np.allclose(GREATER(a, b).values, np.maximum(a.values, b.values))
    assert np.allclose(GREATER(a, 0.0).values, np.maximum(a.values, 0.0))   # scalar y


def test_less_elementwise_and_scalar():
    a, b = _wide(5), _wide(6)
    assert np.allclose(LESS(a, b).values, np.minimum(a.values, b.values))
    assert np.allclose(LESS(a, 0.0).values, np.minimum(a.values, 0.0))      # scalar y


def test_imax_index_within_window():
    # qlib IdxMax: position of the max INSIDE the trailing window (0 = oldest bar).
    s = _small({"x": [3.0, 5.0, 2.0, 1.0, 4.0]}, 5)
    assert IMAX(s, 5).iloc[-1]["x"] == 1.0            # max 5.0 sits at window index 1


def test_imin_index_within_window():
    # qlib IdxMin: position of the min INSIDE the trailing window (0 = oldest bar).
    s = _small({"x": [3.0, 5.0, 2.0, 1.0, 4.0]}, 5)
    assert IMIN(s, 5).iloc[-1]["x"] == 3.0            # min 1.0 sits at window index 3


def test_sma_cn_recursion():
    # constant is a fixed point of Y_t = (m*x_t + (n-m)*Y_{t-1}) / n
    const = _small({"c": [7.0, 7.0, 7.0]}, 3)
    assert np.allclose(SMA_CN(const, 2, 1)["c"].values, 7.0)
    # manual n=2, m=1, x=[1,3,5]: Y0=1, Y1=(3+1)/2=2, Y2=(5+2)/2=3.5
    x = _small({"x": [1.0, 3.0, 5.0]}, 3)
    assert np.allclose(SMA_CN(x, 2, 1)["x"].values, [1.0, 2.0, 3.5])


def test_wma_cn_weights():
    const = _small({"c": [4.0, 4.0, 4.0]}, 3)
    assert np.allclose(WMA_CN(const, 3).iloc[-1].values, 4.0)   # normalized weights sum to 1
    # window [1,2,3] (oldest->newest); GTJA weights 0.9**i, newest weighs most
    x = _small({"x": [1.0, 2.0, 3.0]}, 3)
    w = 0.9 ** np.arange(2, -1, -1, dtype=float)
    w /= w.sum()
    expected = float(np.dot([1.0, 2.0, 3.0], w))
    assert np.isclose(WMA_CN(x, 3).iloc[-1]["x"], expected)


def test_count_boolean():
    cond = _small({"m": [True, True, False, True, False, True, True, True]}, 8)
    # trailing count of True over the last 4 bars: [F, T, T, T] -> 3
    assert COUNT(cond, 4).iloc[-1]["m"] == 3.0


def test_sumif_conditional_sum():
    x = _small({"v": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]}, 8)
    cond = _small({"v": [True, False, True, False, True, False, True, False]}, 8)
    # last 4 bars x=[5,6,7,8] with cond=[T,F,T,F] -> 5 + 7 = 12
    assert SUMIF(x, cond, 4).iloc[-1]["v"] == 12.0


def test_highday_bars_since_max():
    # GTJA HIGHDAY: bars since the max (0 = current bar). max at window idx 1 -> 5-1-1 = 3
    s = _small({"x": [3.0, 5.0, 2.0, 1.0, 4.0]}, 5)
    assert HIGHDAY(s, 5).iloc[-1]["x"] == 3.0


def test_lowday_bars_since_min():
    # GTJA LOWDAY: bars since the min (0 = current bar). min at window idx 3 -> 5-1-3 = 1
    s = _small({"x": [3.0, 5.0, 2.0, 1.0, 4.0]}, 5)
    assert LOWDAY(s, 5).iloc[-1]["x"] == 1.0


def test_regresi_perfect_relation_zero():
    a = _wide(7)
    y = 2.0 * a                                        # y = 2x -> residual of y on x ~ 0
    resid = REGRESI(y, a, 30).iloc[-1]
    assert np.allclose(resid.values, 0.0, atol=1e-9)
