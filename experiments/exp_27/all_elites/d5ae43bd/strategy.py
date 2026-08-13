from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Institutional Flow Proxy: Return-Volume correlation (60-day)
    # Captures trend-following persistence in institutional activity
    flow = CORR(ret, vol, 60)
    
    # 2. Microstructure Pressure: Relative price deviation from VWAP
    # Normalized by daily range to adapt to volatility regimes
    pressure = (close - vwap) / (high - low + 1e-9)
    
    # 3. Non-linear Composite construction
    # Using SIGNEDPOWER to amplify consensus between flow and pressure
    # ZSCORE ensures stable cross-sectional input for the projection
    raw_signal = SIGNEDPOWER(flow, 2) * SIGNEDPOWER(pressure, 2)
    
    # 4. Temporal Smoothing: 30-day EMA to balance responsiveness and turnover
    # Moderately short window captures recent shifts while suppressing noise
    smoothed = EMA(raw_signal, 30)

    # Final cross-sectional ranking provides a stationary distribution
    # for the beta-neutral projection mechanism
    return ZSCORE(RANK(smoothed))