from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required series
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Recency component: IMAX 30-day window normalized
    recency = IMAX(h, 30) / 30
    
    # Volatility adjustment: Inverse of the 60-day high volatility
    vol_adj = 1.0 / (TS_STD(h, 60) + 1e-12)
    
    # Pressure component: Relative divergence from VWAP
    pressure = (c / vw) - 1.0
    
    # Combine: Scale recency by volatility and add pressure signal
    raw_signal = RANK(recency * vol_adj) + RANK(pressure)
    
    # Smoothing: Reduce churn with EMA
    smoothed_signal = EMA(raw_signal, 20)
    
    return smoothed_signal