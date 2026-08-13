from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, TS_SUM, SHIFT

def get_parkinson_vol(high, low, window=22):
    # Calculate Parkinson volatility for intraday range-based risk estimation
    log_range = (np.log(high) - np.log(low)) ** 2
    return np.sqrt(TS_SUM(log_range, window) / (4.0 * np.log(2.0) * window)) + 1e-9

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Overnight Gap signal: captures drift occurring outside trading hours
    gap = (o / (prev_c + 1e-9)) - 1.0
    
    # 2. Intraday Pressure: mean reversion signal based on deviation from VWAP
    pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 3. Volatility-of-Volatility Filter
    # Damps names with exploding range-based volatility to prevent tail-risk exposure
    p_vol = get_parkinson_vol(h, l, 22)
    vol_of_vol = p_vol / EMA(p_vol, 60)
    
    # 4. Composite signal assembly
    # Combine gap and pressure with a volatile-dampening filter
    raw_signal = (gap - 0.5 * pressure) / (1.0 + vol_of_vol)
    
    # 5. Adaptive smoothing and cross-sectional normalization
    # EMA with a 20-day window to capture short-term regime persistence without drowning in lag
    smoothed = EMA(raw_signal, 20)
    
    return RANK(smoothed)