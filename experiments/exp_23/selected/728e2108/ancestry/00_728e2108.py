from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Structural Trend: 60-day decay-weighted momentum
    trend = DECAYLINEAR(c, 60)
    
    # 2. Microstructure: 5-day VWAP deviation (mean reversion)
    micro = -(c / vwap - 1)
    
    # 3. Overnight Gap: Intraday/overnight decomposition for alpha
    # Captured as the log-return of open relative to previous close
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1) 
    smoothed_gap = DECAYLINEAR(gap, 40)

    # 4. Integrate components and normalize
    # Combining trend, microstructure, and gaps provides signal diversity
    raw_signal = trend + micro + smoothed_gap
    
    # 5. Volatility scaling to address regime risk
    # Non-linear volatility proxy stabilizes signal during market stress
    vol = TS_STD(ret, 20)
    scaled_signal = raw_signal / (vol + 1e-6)
    
    # 6. Cross-sectional normalization for market neutrality
    # Using ZSCORE improves robustness against outliers compared to raw rank
    return ZSCORE(scaled_signal)