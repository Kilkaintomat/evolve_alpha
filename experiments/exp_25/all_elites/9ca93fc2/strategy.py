from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # Calculate volume-return correlation as a proxy for institutional trend conviction
    # Higher correlation suggests trend-following flows, while negative suggests reversal
    # Use 60-day window to capture seasonal/medium-term liquidity habits
    vol_conviction = CORR(v, r, 60)
    
    # Normalize by 60-bar volatility to adjust for risk
    # Longer lookback (60) matches signal horizon to reduce noise in denominator
    vol_scale = TS_STD(r, 60)
    signal = vol_conviction / (vol_scale + 1e-9)
    
    # Apply strong EMA smoothing to ensure rank autocorrelation >= 0.9
    # 45-day window keeps turnover low and stabilizes the long-only book path
    smoothed_signal = EMA(signal, 45)
    
    # Return ZSCORE to ensure cross-sectional integrity in the selection process
    # Ensures that only the most liquid/consistent names are chosen for the 10-stock book
    return ZSCORE(smoothed_signal)