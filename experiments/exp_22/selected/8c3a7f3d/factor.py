from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, TS_STD, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Structural Trend: IMAX counts days since 30-day high to identify momentum
    trend_signal = IMAX(h, 30) / 30.0
    
    # 2. Microstructure: Capture intraday pressure via Close/VWAP deviation
    pressure = c / vwap.replace(0.0, np.nan)
    
    # 3. Macro-conditioning: Brent oil trend as a regime filter for MOEX structural sensitivity
    brent_trend = EMA(brent.pct_change(), 10)
    
    # 4. Composite signal creation: Combine trend, microstructure, and macro tilt
    # We use 10-day EMA to increase responsiveness per insights on performance bottleneck
    raw_signal = (RANK(trend_signal) - RANK(pressure)) * (1.0 + brent_trend)
    
    # 5. Volatility Normalization: Prioritize lower-volatility stocks to manage risk
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaler = 1.0 / (vol + 1e-9)
    
    # Final ranking with weight stabilization to reduce turnover costs
    # RANK() before DECAYLINEAR ensures signal persistence without excessive churn
    final_factor = RANK(raw_signal * RANK(vol_scaler))
    
    return DECAYLINEAR(final_factor, 10)