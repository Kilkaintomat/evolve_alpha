from __future__ import annotations
import numpy as np
import pandas as pd
from helper import EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Liquidity pressure signal: Difference between close and vwap relative to price
    # This captures short-term microstructure friction
    liquidity_pressure = (c - vw) / c
    
    # Macro-tilt: 60-day trend in currency to condition the exposure
    # FX trend provides context for volatility and liquidity regimes
    fx_trend = (fx / SHIFT(fx, 60)) - 1
    
    # Apply EMA smoothing to the signal to ensure stability and reduce turnover
    # A 20-day window balances responsiveness with signal persistence
    smoothed_signal = EMA(liquidity_pressure, 20)
    
    # Combine the microstructure signal with the macro-tilt
    # Multiplicative interaction scales the factor by the current macro regime
    return smoothed_signal * (1.0 + fx_trend)