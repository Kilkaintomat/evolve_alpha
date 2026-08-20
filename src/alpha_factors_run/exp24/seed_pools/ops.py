"""Extra operator vocabulary for the Alpha158/101/191 pools, via `from seed_pools.ops import ...`.

These are the operators the three formula libraries need that are NOT already in
`alpha_factors.helper` (which stays byte-identical so the evolution DSL vocabulary is
unchanged). Same contract as `helper`: candidates work on a wide (begin index, secid columns)
frame; cross-sectional operators act per bar (axis=1); time-series operators roll strictly into
the past. Window arguments count bars of the daily working horizon. All operators are NaN-safe
and never read the future (SMA_CN's recursion is past-only, so seeds still pass prefix-replay).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T", "RESI_T",
    "QUANTILE", "GREATER", "LESS", "INDNEUTRALIZE", "IMAX", "IMIN",
    "SMA_CN", "WMA_CN", "COUNT", "SUMIF", "HIGHDAY", "LOWDAY", "REGRESI",
]


def _mp(window: int, frac: float = 0.5, floor: int = 2) -> int:
    return max(floor, int(window * frac))


# --- rolling pairwise / power / product ----------------------------------------

def COVARIANCE(x, y, d: int):
    """Elementwise trailing rolling covariance of two aligned frames over *d* bars."""
    return x.rolling(d, min_periods=max(5, _mp(d))).cov(y, pairwise=False)


def SIGNEDPOWER(x, a):
    """Signed power sign(x)*|x|**a, preserving the sign of x (Kakushadze convention)."""
    return np.sign(x) * np.abs(x) ** a


def PRODUCT(x, d: int):
    """Trailing rolling product over *d* bars."""
    return x.rolling(d, min_periods=_mp(d)).apply(np.prod, raw=True)


# --- rolling regression on the time ramp (qlib BETA / RSQR / RESI) -------------

def _reg_on_time(a: np.ndarray) -> tuple[float, float, float]:
    """OLS of the window *a* on its local time ramp; return (slope, r2, residual_at_last)."""
    y = np.asarray(a, dtype=float)
    t_all = np.arange(len(y), dtype=float)
    mask = ~np.isnan(y)
    if int(mask.sum()) < 2:
        return np.nan, np.nan, np.nan
    t, yy = t_all[mask], y[mask]
    tc = t - t.mean()
    denom = float((tc * tc).sum())
    if denom <= 0.0:
        return np.nan, np.nan, np.nan
    yc = yy - yy.mean()
    slope = float((tc * yc).sum() / denom)
    intercept = float(yy.mean() - slope * t.mean())
    ss_tot = float((yc * yc).sum())
    ss_res = float(((yy - (slope * t + intercept)) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0.0 else np.nan
    last = len(y) - 1
    resid_last = float(y[last] - (slope * last + intercept)) if not np.isnan(y[last]) else np.nan
    return slope, r2, resid_last


def SLOPE_T(x, d: int):
    """Trailing rolling OLS slope of x regressed on the time ramp over *d* bars (qlib BETA)."""
    return x.rolling(d, min_periods=max(5, _mp(d))).apply(lambda a: _reg_on_time(a)[0], raw=True)


def RSQUARE_T(x, d: int):
    """Trailing rolling R^2 of x regressed on the time ramp over *d* bars (qlib RSQR)."""
    return x.rolling(d, min_periods=max(5, _mp(d))).apply(lambda a: _reg_on_time(a)[1], raw=True)


def RESI_T(x, d: int):
    """Trailing rolling OLS residual (current bar) of x on the time ramp over *d* bars (qlib RESI)."""
    return x.rolling(d, min_periods=max(5, _mp(d))).apply(lambda a: _reg_on_time(a)[2], raw=True)


# --- rolling quantile / elementwise min-max ------------------------------------

def QUANTILE(x, d: int, q: float):
    """Trailing rolling q-quantile over *d* bars (qlib QTLU q=0.8 / QTLD q=0.2)."""
    return x.rolling(d, min_periods=_mp(d)).quantile(q)


def GREATER(x, y):
    """Elementwise maximum of x and y (scalar y allowed)."""
    return np.maximum(x, y)


def LESS(x, y):
    """Elementwise minimum of x and y (scalar y allowed)."""
    return np.minimum(x, y)


def INDNEUTRALIZE(x, groups=None):
    """WorldQuant IndNeutralize(x, group): cross-sectionally demean x within each group.

    Kakushadze 2016 (arXiv:1601.00991): IndNeutralize(x, g) subtracts, per bar, the mean of
    x within group g. `groups` selects the grouping of x's secid columns:
      * None                    -> whole universe as one group (plain cross-sectional demean);
      * Series / dict           -> a static secid->sector map (same sector every bar);
      * DataFrame (bar x secid) -> a PER-BAR sector label. Used for the FROM-gated MOEX
        ``sector`` column, where a name is whole-market before it joins its sector index.
    Cells with no/empty ("") sector on a bar fall back to whole-market demeaning for that bar.
    MOEX has no industry field, so `groups` is the MOEX sector-index membership
    (scripts/fetch_sector.py, panel column ``sector``). Rank-only uses are unchanged within a
    group (a per-group constant shift preserves order); TS_CORR/DELTA/TS_RANK see the demeaned
    series and do change."""
    if not isinstance(x, pd.DataFrame):
        return x - x.mean()
    if groups is None:
        return x.sub(x.mean(axis=1), axis=0)

    mkt = x.mean(axis=1)  # per-bar whole-market mean = the fallback
    if isinstance(groups, pd.DataFrame):
        gf = groups.reindex(index=x.index, columns=x.columns)
    else:
        g = pd.Series(groups).reindex(x.columns)
        gf = pd.DataFrame(np.repeat(g.to_numpy()[None, :], len(x), axis=0),
                          index=x.index, columns=x.columns)
    empty = gf.isna() | (gf.astype(str).isin(("", "nan")))
    out = x.sub(mkt, axis=0)  # everyone starts at whole-market demean; sector cells overwritten
    labels = [s for s in pd.unique(gf.where(~empty).to_numpy().ravel())
              if isinstance(s, str) and s != ""]
    for s in labels:
        m = (gf == s) & ~empty
        mv = m & x.notna()
        cnt = mv.sum(axis=1)
        grp_mean = x.where(mv).sum(axis=1) / cnt.where(cnt > 0)
        out = out.mask(m, x.sub(grp_mean, axis=0))
    return out


# --- index-of-extreme inside the window vs bars-since-extreme -------------------

def IMAX(x, d: int):
    """qlib IdxMax: index of the maximum INSIDE the trailing window (0 = oldest bar)."""
    return x.rolling(d, min_periods=_mp(d)).apply(lambda a: float(np.nanargmax(a)), raw=True)


def IMIN(x, d: int):
    """qlib IdxMin: index of the minimum INSIDE the trailing window (0 = oldest bar)."""
    return x.rolling(d, min_periods=_mp(d)).apply(lambda a: float(np.nanargmin(a)), raw=True)


def HIGHDAY(x, d: int):
    """GTJA HIGHDAY: bars since the maximum of the trailing window (0 = current bar)."""
    return x.rolling(d, min_periods=_mp(d)).apply(
        lambda a: float(len(a) - 1 - np.nanargmax(a)), raw=True)


def LOWDAY(x, d: int):
    """GTJA LOWDAY: bars since the minimum of the trailing window (0 = current bar)."""
    return x.rolling(d, min_periods=_mp(d)).apply(
        lambda a: float(len(a) - 1 - np.nanargmin(a)), raw=True)


# --- GTJA recursive / weighted smoothing ---------------------------------------

def _sma_recur(col: np.ndarray, n: int, m: int) -> np.ndarray:
    """Past-only recursion Y_t=(m*x_t+(n-m)*Y_{t-1})/n; seed with the first valid value."""
    out = np.full(len(col), np.nan, dtype=float)
    prev = np.nan
    for i in range(len(col)):
        v = col[i]
        if np.isnan(v):
            out[i] = prev            # carry the last smoothed value across gaps
            continue
        prev = v if np.isnan(prev) else (m * v + (n - m) * prev) / n
        out[i] = prev
    return out


def SMA_CN(x, n: int, m: int):
    """GTJA recursive smoothing Y_t=(m*x_t+(n-m)*Y_{t-1})/n over past bars only."""
    if isinstance(x, pd.DataFrame):
        data = {c: _sma_recur(x[c].to_numpy(dtype=float), n, m) for c in x.columns}
        return pd.DataFrame(data, index=x.index, columns=x.columns)
    return pd.Series(_sma_recur(np.asarray(x, dtype=float), n, m), index=x.index)


def WMA_CN(x, n: int):
    """GTJA weighted moving average with 0.9**i decay (recent bars weigh most), past-only."""
    w = 0.9 ** np.arange(n - 1, -1, -1, dtype=float)   # oldest ... newest
    w /= w.sum()
    return x.rolling(n).apply(lambda a: float(np.dot(a, w)), raw=True)


# --- rolling conditional aggregation / regression residual ---------------------

def COUNT(cond, d: int):
    """Trailing rolling count of True in the boolean *cond* over *d* bars."""
    return cond.astype(float).rolling(d, min_periods=_mp(d)).sum()


def SUMIF(x, cond, d: int):
    """Trailing rolling sum of x over bars where *cond* is True, within *d* bars."""
    return x.where(cond, 0.0).rolling(d, min_periods=_mp(d)).sum()


def REGRESI(y, x, d: int):
    """Trailing rolling OLS residual of y on x at the current bar over *d* bars.

    Every moment is taken over the bars where BOTH series are present: a covariance over the
    common bars divided by a variance over all bars of x scales the slope by
    (n_x - 1) / (n_common - 1), and the means would be centred on different subsamples.
    """
    mp = max(5, _mp(d))
    both = y.notna() & x.notna()
    ym, xm = y.where(both), x.where(both)
    n = both.rolling(d, min_periods=1).sum()
    nz = n.where(n > 0)
    sx = xm.rolling(d, min_periods=1).sum()
    sy = ym.rolling(d, min_periods=1).sum()
    cov = (xm * ym).rolling(d, min_periods=1).sum() - sx * sy / nz
    var = (xm * xm).rolling(d, min_periods=1).sum() - sx * sx / nz
    beta = (cov / var.where(var > 0)).where(n >= mp)
    return (y - sy / nz) - beta * (x - sx / nz)
