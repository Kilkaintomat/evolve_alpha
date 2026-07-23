from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, TS_STD, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Idiosyncratic return (beta-neutral) using 63-bar window
    # Captured as firm-specific component to isolate alpha
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud illiquidity measure: abs(ret) / value
    # We invert this to filter for higher liquidity, which improves tradeability
    amihud = (resid_ret.abs() / (value + 1e-12)).fillna(0)
    
    # 3. Trend conviction: SLOPE_T over 63 bars
    # High-quality trends show consistent slope behavior, filtered by path quality
    trend_conviction = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)
    
    # 4. Volume activity: Relative volume EMA
    # Indicates participation support for the current price trend
    vol_ma = EMA(vol, 63)
    vol_support = vol / (vol_ma + 1e-12)

    # 5. Additive ranking blend with rank normalization
    # Ranking each component prevents any single scale from dominating the structure
    # Amihud is inverted so that lower illiquidity (higher liquidity) gets higher rank
    raw_signal = RANK(resid_ret) + RANK(trend_conviction) + RANK(vol_support) - RANK(amihud)
    
    # 6. Smooth the signal to maintain rank autocorrelation and reduce turnover
    # 63 bars balances responsiveness with the 10x-turnover-target profile
    smoothed_signal = EMA(raw_signal, 63)
    
    # 7. Final ZSCORE for stable book cross-sectional sorting
    return RANK(smoothed_signal)