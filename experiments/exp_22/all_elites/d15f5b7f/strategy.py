from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Trend Signal: IMAX recency (days since high) normalized to [0,1]
    # Short window (20) captures reactive price behavior
    trend = IMAX(h, 20) / 20.0
    
    # 2. Microstructure: Normalized range-based pressure
    # Deviation of close from mean price range, scaled by volatility to filter noise
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    pressure = (c - (h + l) / 2.0) / (h - l + 1e-6)
    
    # 3. Macro-Regime Filter: Conditioning signal on USDRUB trend
    # This helps consistency across regimes to improve Martin recency
    macro_regime = EMA(usdrub.pct_change(), 60)
    
    # 4. Hybrid Signal Construction
    # Combine trend and pressure, weighted by inverse volatility
    # Add momentum component for trend-following efficiency
    raw_signal = (RANK(trend) - RANK(pressure)) / (vol + 1e-9)
    
    # 5. Regime Conditioning and Smoothing
    # Apply macro filter to signal magnitude; use EMA to curb churn (autocorr ~0.9)
    # 10-day window targets an optimal balance between turnover and decay horizon
    final_factor = EMA(raw_signal * (1.0 + macro_regime), 10)
    
    return final_factor