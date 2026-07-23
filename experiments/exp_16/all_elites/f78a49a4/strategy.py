from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, SLOPE_T, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return using 63-bar window for responsiveness
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Additive feature components, each rank-normalized to handle scale differences
    # Trend Quality: SLOPE/STD ratio acts as a signal of path consistency
    trend_conv = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # Volume support: EMA relative volume trend
    vol_ma = EMA(vol, 63)
    vol_norm = vol / (vol_ma + 1e-12)
    
    # Amihud Liquidity: abs(ret)/value, lower is better (more liquid)
    amihud = (resid_ret.abs() / (val + 1e-12))
    
    # 3. Additive blend of rank-transformed factors
    # Using rank-normalized components ensures the final alpha is smooth
    raw_signal = RANK(trend_conv) + RANK(vol_norm) - RANK(amihud)
    
    # 4. Final smoothing with 63-bar EMA to align with other windows
    # Smoothing reduces high-frequency churn in the cross-sectional ranking
    smoothed = EMA(raw_signal, 63)
    
    # 5. Final output as rank for book construction
    return RANK(smoothed)