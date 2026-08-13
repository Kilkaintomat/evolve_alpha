from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Calculate overnight gap component to diversify signal from volume-only reversal
    gap = (o / c.shift(1)) - 1.0
    # Use abnormal volume to identify institutional liquidity shocks
    vol_ma = TS_MEAN(v, 60)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    # Normalized price channel with 20-day window for broader trend capture
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    # Combine price-position and abnormal volume via correlation, smoothed by DECAYLINEAR
    # Using 20-day window to lower turnover compared to the original 6-day version
    signal = TS_CORR(RANK(pos), RANK(abnormal_vol), 20)
    # Incorporate overnight gap to improve signal diversity
    combined = -1.0 * (0.7 * signal + 0.3 * RANK(gap))
    # Apply DECAYLINEAR to smooth the final signal and reduce transaction cost impact
    return DECAYLINEAR(combined, 5)