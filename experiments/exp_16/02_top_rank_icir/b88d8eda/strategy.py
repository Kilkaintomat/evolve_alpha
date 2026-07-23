from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE, TS_STD, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return: 90-day beta-neutralization to capture firm-specific alpha
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Additive Component 1: Residual Momentum
    # Smoothly captures idiosyncratic performance trends
    mom = RANK(EMA(resid_ret, 63))
    
    # 3. Additive Component 2: Volume-based conviction (Abnormal Volume)
    # Normalizing via RANK ensures robustness against volume spikes
    vol_ma = EMA(vol, 63)
    vol_conviction = RANK(vol / (vol_ma + 1e-12))
    
    # 4. Additive Component 3: Price Stability (Trend Conviction)
    # Slope/Std captures the quality of the trend path
    trend_conv = RANK(SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12))
    
    # 5. Additive Component 4: Liquidity Penalty
    # Amihud-style penalty prevents churn into illiquid names
    amihud = RANK(abs(ret) / (val + 1e-12))
    
    # 6. Final Signal: Additive blend ensures stable contribution from all features
    # This prevents multiplicative outliers and maintains cross-sectional distribution
    raw_signal = mom + vol_conviction + trend_conv - amihud
    
    # 7. Smoothing with 90-bar window to force low turnover and high persistence
    # This aligns the factor with the <10x annual turnover target
    smoothed_signal = EMA(raw_signal, 90)
    
    # Final cross-sectional normalization for ranking
    return ZSCORE(smoothed_signal)