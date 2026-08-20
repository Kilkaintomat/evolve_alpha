from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, RANK, ZSCORE, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Use a 20-day trend slope as a signal of local momentum
    trend = SLOPE_T(c, 20)
    
    # Incorporate daily turnover as a liquidity-based weighting factor
    # Dividing trend by turnover penalizes low-volume moves (likely noise)
    # and highlights strong institutional volume trends
    liq_flow = trend / (t + 1e-9)
    
    # Apply EMA smoothing (half-life roughly 15 days) to enhance signal decay horizon
    # and significantly reduce turnover churn
    smoothed_signal = EMA(liq_flow, 15)
    
    # Standardize cross-sectionally to handle market-wide regimes
    # before final ranking calculation
    norm_signal = ZSCORE(smoothed_signal)
    
    # Return raw ranks to maximize ordinal information utility
    return RANK(norm_signal)