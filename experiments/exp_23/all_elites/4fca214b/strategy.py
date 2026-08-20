from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. VWAP-Relative Intraday Intensity
    # Using vwap instead of raw range helps capture price-volume execution pressure
    # Add 1e-9 to avoid division by zero
    intraday_intensity = ((c - l) - (h - c)) / ((h - l).replace(0.0, np.nan) + 1e-9)
    vol_flow = intraday_intensity * v
    
    # 2. Macro-Regime Gate (USDRUB Trend)
    # Normalize factor by the recent macro trend to adjust for market-regime volatility
    # 20-day trend of USDRUB as a signal multiplier
    macro_trend = (usdrub / usdrub.shift(20)) - 1
    macro_gate = np.sign(macro_trend.rolling(20).mean())
    
    # 3. Smoothing and Cross-sectional Ranking
    # Increased DECAYLINEAR window to 60 days to lower signal turnover and churn
    smoothed_signal = DECAYLINEAR(vol_flow, 60)
    
    # Apply the macro gate to the signal to condition for market environment
    final_factor = smoothed_signal * macro_gate
    
    # Standardize via SCALE/RANK for cross-sectional stability in long-only book
    return SCALE(RANK(final_factor))