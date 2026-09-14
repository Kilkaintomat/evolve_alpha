from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use raw prices directly to avoid EMA lag while maintaining stochastic context
    mean_rev = (c - TS_MEAN(c, 20)) / (TS_STD(c, 20) + 1e-12)
    # Reduced stochastic window to 50 bars to capture more granular mean reversion regimes
    stoch = (c - TS_MIN(l, 50)) / (TS_MAX(h, 50) - TS_MIN(l, 50) + 1e-12)

    # Volatility-adjusted momentum component to favor stable trending assets
    vol_adj_mom = mean_rev / (TS_STD(ret, 60) + 1e-12)

    # Volume normalization filter using relative turnover
    v_norm = v / (TS_MEAN(v, 60) + 1e-12)
    
    # Combine signals additively to prevent tail-dependence and improve stability
    raw_combined = RANK(vol_adj_mom) + RANK(stoch) + RANK(v_norm)

    # Beta neutralization using a 20-bar window for regime-aware idiosyncratic returns
    beta = REGBETA(raw_combined, mkt, 20)
    resid = raw_combined - (beta.shift(1) * mkt)

    # Apply non-linear scaling to emphasize outliers before final standardization
    scaled_resid = SIGNEDPOWER(resid, 1.5)

    # Standardize output for stable cross-sectional positioning
    return ZSCORE(scaled_resid)