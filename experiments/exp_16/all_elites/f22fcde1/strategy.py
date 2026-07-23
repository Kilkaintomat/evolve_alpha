from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_SUM, SHIFT, REGBETA, EMA, RANK
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary data and unstacking to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Idiosyncratic return: residualize vs IMOEX to isolate company-specific momentum.
    # Using a 90-bar window for stable beta estimation.
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Volume RSI calculation: capture the intensity of volume delta across a 60-bar window.
    # dv: daily change in volume. 
    dv = v - SHIFT(v, 1)
    vol_rsi = (TS_SUM(GREATER(dv, 0.0), 60) - TS_SUM(GREATER(-dv, 0.0), 60)) / (TS_SUM(dv.abs(), 60) + 1e-12)
    
    # Signal combination: multiplicative interaction between residual trend and volume intensity.
    # This filters for trends that appear conviction-based, as supported by relative volume changes.
    raw_signal = resid_ret * vol_rsi
    
    # Smoothing: 90-bar EMA to dramatically reduce signal turnover and enhance rank persistence.
    # This aligns the factor with low-turnover survivor profiles in the archive.
    smoothed_signal = EMA(raw_signal, 90)
    
    # Final ranking for cross-sectional uniformity, ensuring the book holds the most persistent names.
    return RANK(smoothed_signal)