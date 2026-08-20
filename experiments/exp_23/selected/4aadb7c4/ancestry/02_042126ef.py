from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price and volume data
    # Using adj_close and vwap to measure price-volume divergence
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Calculate price-VWAP divergence (20-day moving average)
    # Divergence from VWAP helps identify stocks trading away from average liquidity price
    divergence = (c / v - 1).rolling(20).mean()
    
    # 2. Add volume weight to prioritize trend conviction
    # Normalizing volume by a 60-day mean identifies abnormal liquidity influx
    vol_norm = vol / TS_MEAN(vol, 60)
    raw_signal = divergence * vol_norm
    
    # 3. Smooth with a moderate DECAYLINEAR window (60-day)
    # Shorter window than before to improve responsiveness and reduce autocorrelation
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 4. Final cross-sectional ZSCORE to standardize the output
    # Ensures market neutrality and robustness to cross-sectional outliers
    return ZSCORE(smoothed)