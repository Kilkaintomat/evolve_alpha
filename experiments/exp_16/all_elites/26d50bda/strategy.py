from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 63-bar lookback for robustness.
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-weighted consistency: Relative volume trend.
    vol_ma = EMA(vol, 63)
    vol_weight = vol / (vol_ma + 1e-12)
    
    # 3. Amihud-inspired illiquidity filter: normalize abs return by value traded.
    # Penalyzing high-impact illiquid names improves drawdown resistance.
    illiquidity = abs(ret) / (value + 1e-12)
    
    # 4. Trend-to-volatility ratio as a path-quality filter; aligned to 63 bars.
    trend_conviction = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # 5. Additive ensemble of ZSCORE-normalized components.
    # Using ZSCORE of individual components ensures equalized influence.
    comp1 = ZSCORE(resid_ret)
    comp2 = ZSCORE(vol_weight)
    comp3 = ZSCORE(trend_conviction)
    comp4 = -ZSCORE(illiquidity) # Negative because high illiquidity is undesirable
    
    raw_signal = comp1 + comp2 + comp3 + comp4
    
    # 6. Smooth with 63-bar EMA to improve recency-responsiveness while maintaining persistence.
    smoothed_signal = EMA(raw_signal, 63)
    
    # 7. Final cross-sectional normalization for stable, rankable factor construction.
    return ZSCORE(smoothed_signal)