from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Isolate idiosyncratic return (beta-neutral) using 63-bar window.
    # Captures firm-specific momentum while reducing market correlation.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Define volume intensity as observed volume relative to its 63-day trend.
    # This captures abnormal interest without the brittleness of linear correlation.
    vol_ma = EMA(vol, 63)
    vol_intensity = vol / (vol_ma + 1e-12)
    
    # 3. Combine idiosyncratic return with volume intensity and scale by volatility.
    # Divide by TS_STD to penalize high-volatility, low-conviction assets to lower Ulcer index.
    raw_signal = resid_ret * vol_intensity
    vol_scaled_signal = raw_signal / (TS_STD(raw_signal, 45) + 1e-12)
    
    # 4. Smooth signal with 45-bar EMA for better regime responsiveness.
    # The window of 45 is a balance between recent signal capture and rank persistence.
    smoothed_factor = EMA(vol_scaled_signal, 45)
    
    # 5. Return the wide factor matrix for cross-sectional ranking.
    return smoothed_factor