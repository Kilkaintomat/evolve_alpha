from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking metrics to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    
    # 1. Overnight gap: measures the price move from close to open
    # Mean reversion logic: overnight overreactions usually revert during the day
    overnight_gap = (o - prev_c) / prev_c
    
    # 2. Intraday price-volume divergence: using open-to-close returns
    # Price moves on low relative volume often signal exhaustion
    intraday_ret = (c - o) / o
    volume_pressure = vol / vol.rolling(60).mean() # Relative volume pressure
    
    # Signal construction: combine gap reversion with intraday divergence
    # Negative sign on gap represents mean reversion expectation
    # Dividing return by volume pressure penalizes impulsive moves on low volume
    raw_alpha = (-1.0 * overnight_gap) + (intraday_ret / (volume_pressure.replace(0, 1e-6)))
    
    # 3. Smoothing and normalization
    # DECAYLINEAR (60) reduces signal noise and turnover to curb the regularizer
    # ZSCORE forces cross-sectional distribution to improve ranking stability
    smoothed = DECAYLINEAR(raw_alpha, 60)
    return ZSCORE(smoothed)