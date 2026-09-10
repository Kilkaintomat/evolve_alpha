"""Operator vocabulary exposed to factor candidates via `from helper import *`.

QuantaAlpha-style cross-sectional and time-series operators over a wide (begin index, secid
columns) frame. A candidate unstacks a panel column to that shape, composes these operators
into one continuous factor, and returns the resulting (begin, secid) matrix. The harness owns
time stepping and look-ahead protection, so operators only describe the transform. Cross-
sectional operators act per bar (axis=1); time-series operators roll strictly into the past.
Window arguments count bars of the working horizon (daily or hourly). All operators are NaN-safe and
never read the future.
"""
from __future__ import annotations

import builtins

import numpy as np
import pandas as pd

__all__ = [
    "RANK", "ZSCORE", "SCALE",
    "TS_MEAN", "TS_STD", "TS_SKEW", "TS_MAX", "TS_MIN", "TS_SUM", "TS_RANK",
    "TS_ARGMAX", "TS_ARGMIN", "EMA",
    "DELTA", "SHIFT", "DECAYLINEAR", "REGBETA", "CORR", "TS_CORR",
    "SIGN", "LOG", "ABS", "abs",
]


def _mp(window: int, frac: float = 0.5, floor: int = 2) -> int:
    return max(floor, int(window * frac))


# --- cross-sectional (per bar) -------------------------------------------------

def RANK(x):
    """Cross-sectional rank in [0, 1] per bar. DataFrame -> per row; Series -> over the bar."""
    if isinstance(x, pd.DataFrame):
        return x.rank(axis=1, pct=True)
    return x.rank(pct=True)


def ZSCORE(x):
    """Cross-sectional z-score per bar; zero-dispersion bars map to 0."""
    if isinstance(x, pd.DataFrame):
        sd = x.std(axis=1).replace(0.0, np.nan)
        return x.sub(x.mean(axis=1), axis=0).div(sd, axis=0)
    sd = x.std()
    return (x - x.mean()) / sd if sd and sd == sd and sd > 0 else x * 0.0


def SCALE(x):
    """Cross-sectional L1 scale per bar so sum|x| = 1."""
    if isinstance(x, pd.DataFrame):
        return x.div(x.abs().sum(axis=1).replace(0.0, np.nan), axis=0)
    d = x.abs().sum()
    return x / d if d else x * 0.0


# --- time series (trailing, past-only) -----------------------------------------

def TS_MEAN(x, window: int):
    """Trailing rolling mean over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).mean()


def TS_STD(x, window: int):
    """Trailing rolling standard deviation over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).std()


def TS_SKEW(x, window: int):
    """Trailing rolling skewness over *window* bars (needs at least 3 points)."""
    return x.rolling(window, min_periods=max(3, _mp(window))).skew()


def TS_MAX(x, window: int):
    """Trailing rolling maximum over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).max()


def TS_MIN(x, window: int):
    """Trailing rolling minimum over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).min()


def TS_SUM(x, window: int):
    """Trailing rolling sum over *window* bars."""
    return x.rolling(window, min_periods=_mp(window)).sum()


def TS_RANK(x, window: int):
    """Rank of the current value within the trailing *window*, in (0, 1]."""
    return x.rolling(window).apply(lambda a: (a <= a[-1]).mean(), raw=True)


def TS_ARGMAX(x, window: int):
    """Bars since the maximum of the trailing *window* (0 = the max is the current bar)."""
    return x.rolling(window, min_periods=_mp(window)).apply(
        lambda a: float(len(a) - 1 - np.nanargmax(a)), raw=True)


def TS_ARGMIN(x, window: int):
    """Bars since the minimum of the trailing *window* (0 = the min is the current bar)."""
    return x.rolling(window, min_periods=_mp(window)).apply(
        lambda a: float(len(a) - 1 - np.nanargmin(a)), raw=True)


def EMA(x, span: int):
    """Exponential moving average with the given *span*, trailing (past-only)."""
    return x.ewm(span=span, min_periods=_mp(span), adjust=False).mean()


def DELTA(x, periods: int):
    """Difference versus *periods* bars ago (periods > 0 looks back)."""
    if periods < 0:
        raise ValueError("DELTA periods must be positive: negative periods read the future")
    return x - x.shift(periods)


def SHIFT(x, periods: int):
    """Value *periods* bars ago (periods > 0 only; past)."""
    if periods < 0:
        raise ValueError("SHIFT periods must be positive: negative periods read the future")
    return x.shift(periods)


def DECAYLINEAR(x, window: int):
    """Linearly weighted moving average over *window* bars; recent bars weigh more."""
    w = np.arange(1, window + 1, dtype=float)
    w /= w.sum()
    return x.rolling(window).apply(lambda a: float(np.dot(a, w)), raw=True)


def REGBETA(y, x, window: int):
    """Trailing rolling regression slope of *y* on *x* over *window* bars.

    With *y* a wide (begin, secid) frame and *x* the market return (a Series or a broadcast
    frame), returns each name's rolling beta versus the market.

    Numerator and denominator are computed over THE SAME bars: a name with a gap (halt, a
    day without trades, the bars before it was listed) would otherwise divide a covariance
    taken over the common bars by a variance taken over every bar of *x* in the window, and
    the slope is scaled by (n_x - 1) / (n_common - 1). One missing bar out of ten shifts the
    estimate by 10%.

    The moments are accumulated as rolling sums (past-only, no centring by a full-sample
    mean, which would make the result depend on future bars). That form is meant for return
    series; on raw price levels the subtraction of near-equal large numbers costs precision.
    """
    mp = max(5, _mp(window))
    yy = y if isinstance(y, pd.DataFrame) else y.to_frame()
    xx = (pd.DataFrame({c: x for c in yy.columns}, index=yy.index)
          if isinstance(x, pd.Series) else x.reindex(index=yy.index, columns=yy.columns))
    both = yy.notna() & xx.notna()
    ym, xm = yy.where(both), xx.where(both)
    n = both.rolling(window, min_periods=1).sum()
    sx = xm.rolling(window, min_periods=1).sum()
    sy = ym.rolling(window, min_periods=1).sum()
    sxy = (xm * ym).rolling(window, min_periods=1).sum()
    sxx = (xm * xm).rolling(window, min_periods=1).sum()
    nz = n.where(n > 0)
    cov = sxy - sx * sy / nz
    var = sxx - sx * sx / nz
    out = (cov / var.where(var > 0)).where(n >= mp)
    return out if isinstance(y, pd.DataFrame) else out.iloc[:, 0]


def CORR(y, x, window: int):
    """Trailing rolling Pearson correlation of *y* and a market Series *x* over *window* bars."""
    return y.rolling(window, min_periods=max(5, _mp(window))).corr(x)


def TS_CORR(a, b, window: int):
    """Elementwise trailing rolling correlation of two aligned wide frames (per secid column)."""
    return a.rolling(window, min_periods=max(5, _mp(window))).corr(b, pairwise=False)


# --- elementwise ---------------------------------------------------------------

def ABS(x):
    """Absolute value; preserve pandas labels and the semantics of Python's abs."""
    return builtins.abs(x)


# Explicitly exported for candidates using `from helper import abs`. Delegating to
# the builtin also keeps existing `abs(x)` calls identical after a wildcard import.
abs = ABS


def SIGN(x):
    """Elementwise sign."""
    return np.sign(x)


def LOG(x):
    """Natural log; non-positive inputs map to NaN."""
    return np.log(x.where(x > 0))


# --- seed-pool statistical ops -------------------------------------------------------
# Candidates import these via `from helper import ...`, the canonical path the task
# description documents. The import below must resolve in both worlds: inside the
# candidate sandbox (sys.path = the contract dir, which embeds seed_pools/ops.py) and
# in the source tree (PYTHONPATH=src resolves src/seed_pools). build_run_contract.py
# copies this file byte-identical and verifies sha256, so the block lives here, not in
# the builder.
from seed_pools.ops import (COVARIANCE, SIGNEDPOWER, PRODUCT, SLOPE_T, RSQUARE_T,
                            RESI_T, QUANTILE, GREATER, LESS, IMAX, IMIN, SMA_CN,
                            WMA_CN, COUNT, SUMIF, HIGHDAY, LOWDAY, REGRESI)
__all__ += ["COVARIANCE", "SIGNEDPOWER", "PRODUCT", "SLOPE_T", "RSQUARE_T",
            "RESI_T", "QUANTILE", "GREATER", "LESS", "IMAX", "IMIN", "SMA_CN",
            "WMA_CN", "COUNT", "SUMIF", "HIGHDAY", "LOWDAY", "REGRESI"]
