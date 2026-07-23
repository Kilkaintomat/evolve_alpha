from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 90-bar lookback for structure
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-relative strength: measure of active participation
    # Using 63-day window for consistency across trend components
    vol_ma = EMA(vol, 63)
    vol_weight = vol / (vol_ma + 1e-12)
    
    # 3. Path quality: utilize 63-bar SLOPE_T for robust trend assessment
    trend_conviction = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # 4. Additive blend normalized by ZSCORE to combine signal types
    # This prevents any single component from causing extreme rank swings
    comp_1 = ZSCORE(resid_ret)
    comp_2 = ZSCORE(vol_weight)
    comp_3 = ZSCORE(trend_conviction)
    
    # Combine into a single additive rankable signal
    raw_signal = comp_1 + comp_2 + comp_3
    
    # 5. Smooth with 63-bar EMA to maintain rank persistence while reducing noise
    # The window choice balances reactivity with the turnover constraint
    smoothed = EMA(raw_signal, 63)
    
    # 6. Final RANK provides the stable ordering required for the long-short book
    return RANK(smoothed)