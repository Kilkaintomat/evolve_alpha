from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, TS_MIN, TS_MAX, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # Calculate microstructure anomaly: Abnormal Volume
    # Using 30-day mean to determine liquidity shocks
    vol_ma = TS_MEAN(v, 30)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)

    # Calculate relative price position in 7-day range
    # Faster window (7d) compared to 20d to target transient reversals
    rng = (TS_MAX(h, 7) - TS_MIN(lo, 7)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 7)) / rng

    # Calculate overnight gap as a proxy for microstructure friction
    gap = (o / c_prev) - 1.0
    
    # Combine into a microstructure-sensitive signal
    # Correlation between price position and abnormal volume
    # Signal is anchored by the overnight gap
    signal = TS_CORR(RANK(pos), RANK(abnormal_vol), 7)
    combined = -1.0 * (0.6 * signal + 0.4 * RANK(gap))

    # Smooth final ranks to reduce churn (signal_turnover_ann reduction)
    # DECAYLINEAR(10) balances responsiveness and turnover stability
    return DECAYLINEAR(RANK(combined), 10)