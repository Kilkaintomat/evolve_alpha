from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core microstructure inputs: close, open, high, low, vwap, volume, value
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight Gap: Incorporate overnight returns to capture information flow outside trading sessions
    prev_c = c.shift(1)
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Reactive Parkinson Volatility: Use instantaneous daily high-low range as it responds faster to shocks
    # than rolling volatility standard deviations.
    parkinson_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
    
    # 4. Liquidity: Amihud-style liquidity proxy using value/volume impact
    impact = (val / (v + 1e-9))
    
    # Normalize components using ZSCORE to balance their influence in the final product
    z_exec = ZSCORE(exec_pressure)
    z_gap = ZSCORE(gap)
    z_impact = ZSCORE(1.0 / (impact + 1e-4))
    z_vol = ZSCORE(1.0 / (parkinson_vol + 1e-9))
    
    # Combine signals: Multiplication captures the interaction of these microstructure anomalies
    # We use ranked combination to maintain stability and low turnover.
    raw_signal = z_exec * z_gap * z_impact * z_vol
    
    # Final cross-sectional ranking provides a stable long-only book input
    return RANK(raw_signal)