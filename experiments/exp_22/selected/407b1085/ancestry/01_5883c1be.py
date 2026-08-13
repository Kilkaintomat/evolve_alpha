from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Overnight gap component (normalized) to catch opening price inefficiencies
    gap = (o / c.shift(1)) - 1.0
    
    # Abnormal volume: 10-day window captures shorter-term institutional shocks
    vol_ma = TS_MEAN(v, 10)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    
    # Normalized price channel: 5-day window to emphasize short-term price momentum/reversal
    rng = (TS_MAX(h, 5) - TS_MIN(lo, 5)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 5)) / rng
    
    # Signal: Rank the correlation, then ZSCORE for uniform cross-sectional cross-comparison
    # Using 5-day TS_CORR to be more reactive to MOEX liquidity
    raw_signal = TS_CORR(RANK(pos), RANK(abnormal_vol), 5)
    
    # Combine price-position with gap reversal, applying a volatility-adaptive weight
    # Short-term vol approximation using High/Low range
    vol_dampener = 1.0 / (TS_MEAN(h / lo, 5))
    combined = -1.0 * (0.6 * ZSCORE(raw_signal) + 0.4 * ZSCORE(gap) * vol_dampener)
    
    # DECAYLINEAR(5) smooths the result, balancing reactive alpha with turnover constraints
    return DECAYLINEAR(combined, 5)