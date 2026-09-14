from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from the multi-index panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Increase window to 60 for better stability and lower turnover
    # Stochastic channel position measures where the close sits in the range [0, 1]
    window = 60
    denom = TS_MAX(h, window) - TS_MIN(lo, window) + 1e-12
    stoch = (c - TS_MIN(lo, window)) / denom

    # Use log of volume ratio to dampen impact of extreme volume spikes
    # This prevents high-volume anomalies from dominating the cross-section
    rel_vol = LOG(v / (TS_MEAN(v, window) + 1e-12) + 1.0)

    # Volatility normalization: Divide by recent return standard deviation
    # This weights the signal by inverse volatility, favoring consistent moves
    vol_adj = 1.0 / (TS_STD(ret, window) + 1e-12)

    # Combined signal: Momentum channel * volume strength * inverse volatility
    combined = stoch * rel_vol * vol_adj

    # Final cross-sectional normalization ensures robust ranking per bar
    return ZSCORE(combined)