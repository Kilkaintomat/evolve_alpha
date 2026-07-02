"""Convert a continuous cross-sectional factor into dollar-neutral position weights.

The report's converter maps the factor to a continuous confidence s in [-1, 1] and then to a
money weight w_i = s_i / sum_j |s_j|, so the book is dollar-neutral (sum w = 0) and fully
invested (sum |w| = 1). Sign is the side, magnitude is the stake. The three-class {-1, 0, +1}
signal is a selectable special case (hard quantile threshold). Applied per bar.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_QUANTILE = 0.2      # top and bottom 20 percent for the three-class mode
DEFAULT_MODE = "continuous_rank"


def _s_wide(factor: pd.DataFrame, mode: str, quantile: float, clip: float) -> pd.DataFrame:
    """Map a wide (begin x secid) factor to a centered confidence s in [-clip, clip] per bar."""
    if mode == "continuous_rank":
        # rank in (0,1] per bar, shift to [-1,1], then demean for exact neutrality
        s = 2.0 * factor.rank(axis=1, pct=True) - 1.0
    elif mode == "continuous_tanh":
        mu = factor.mean(axis=1)
        sd = factor.std(axis=1).replace(0.0, np.nan)
        s = np.tanh(factor.sub(mu, axis=0).div(sd, axis=0))
    elif mode == "three_class":
        lo = factor.quantile(quantile, axis=1)
        hi = factor.quantile(1.0 - quantile, axis=1)
        s = pd.DataFrame(0.0, index=factor.index, columns=factor.columns).where(factor.notna())
        s = s.mask(factor.le(lo, axis=0), -1.0).mask(factor.ge(hi, axis=0), 1.0)
        return s  # already {-1,0,+1}; no centering/clip
    else:
        raise ValueError(f"unknown signal mode {mode!r}")
    s = s.sub(s.mean(axis=1), axis=0)
    return s.clip(-clip, clip)


def factor_to_weights_wide(
    factor: pd.DataFrame, *, mode: str = DEFAULT_MODE,
    quantile: float = DEFAULT_QUANTILE, clip: float = 1.0,
) -> pd.DataFrame:
    """Wide (begin x secid) factor -> dollar-neutral weights per bar (sum|w|=1, sum w~0).

    NaN factor cells abstain (weight 0). Bars with no dispersion produce a flat (all-zero)
    book. Vectorized so it serves both the evolution inner loop and the champion backtest.
    """
    s = _s_wide(factor, mode, quantile, clip)
    num = s.fillna(0.0)
    denom = s.abs().sum(axis=1)
    weights = num.div(denom.where(denom > 1e-12), axis=0)
    return weights.fillna(0.0)


def factor_to_weights(
    factor: pd.Series, *, mode: str = DEFAULT_MODE,
    quantile: float = DEFAULT_QUANTILE, clip: float = 1.0,
) -> pd.Series:
    """One-bar factor (index = secid) -> dollar-neutral weights. Thin wrapper over the wide form."""
    wide = factor.to_frame().T
    w = factor_to_weights_wide(wide, mode=mode, quantile=quantile, clip=clip)
    return w.iloc[0].reindex(factor.index)


def factor_to_signal(factor: pd.Series, *, quantile: float = DEFAULT_QUANTILE) -> pd.Series:
    """Map a cross-sectional factor (index = secid) to {-1, 0, +1} by rank quantile.

    NaN factor values abstain (signal 0). Top quantile -> +1, bottom -> -1, middle -> 0.
    """
    valid = factor.dropna()
    out = pd.Series(0.0, index=factor.index)
    if valid.size < 2:
        return out
    lo = valid.quantile(quantile)
    hi = valid.quantile(1.0 - quantile)
    out.loc[valid.index[valid <= lo]] = -1.0
    out.loc[valid.index[valid >= hi]] = 1.0
    return out
