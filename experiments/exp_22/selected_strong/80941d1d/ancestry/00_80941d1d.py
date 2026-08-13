from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, DECAYLINEAR, IMAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
    # Using 30-day window to maintain responsiveness to local trend cycles
    trend_signal = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)
    
    # 3. Macro-conditioning: Brent oil trend as continuous regime filter
    # Using a 20-day EMA of returns to capture persistent directional moves
    brent_trend = EMA(brent.pct_change(), 20)
    
    # 4. Volatility Normalization: Replace STD with Parkinson range for tail-risk robustness
    # Range based on log-transformed High/Low spread, smoothed to avoid noise
    parkinson_vol = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # 5. Composite signal creation: Combine momentum, microstructure, and macro regime
    # Using continuous brent_trend multiplier instead of binary mask
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
    
    # 6. Apply volatility normalization and final ranking
    # Using RANK() here ensures cross-sectional stability across symbols
    final_factor = RANK(raw_signal * RANK(vol_scaler))
    
    # 7. Smoothing to reduce churn: Increased decay window to 30 days
    # Long decay significantly reduces annual signal turnover, improving fitness
    return DECAYLINEAR(final_factor, 30)