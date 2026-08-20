from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

# Helper to compute volatility regime scaling
def get_relative_parkinson(h, l, window=60):
    # Calculates range-based volatility normalized by its 60-day mean
    log_range = (np.log(h) - np.log(l)) ** 2
    vol = np.sqrt(log_range / (4.0 * np.log(2.0)))
    mean_vol = vol.rolling(window).mean()
    return vol / (mean_vol + 1e-9)

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Price divergence from VWAP
    # Captures intraday mean reversion pressure
    pressure = -(close - vwap) / (close + 1e-9)
    
    # 2. Information Flow: Overnight gap
    # Captures jump risk and structural habit anomalies
    gap = (open_p - close.shift(1)) / (close.shift(1) + 1e-9)
    
    # 3. Volume-weighted Flow Velocity (Conviction Proxy)
    # Normalizing volume by price interaction to identify impulsive vs. structural liquidity moves
    flow = (ret * vol) / (vwap + 1e-9)
    
    # 4. Composite signal generation
    # Combine diverse alpha sources with cross-sectional ZSCORE to normalize impact
    raw_signal = ZSCORE(pressure) + 0.5 * ZSCORE(gap) + 0.8 * ZSCORE(flow)
    
    # 5. Adaptive Risk Scaling
    # Normalize by relative Parkinson volatility to damp noise in high-volatility regimes
    rel_vol = get_relative_parkinson(h, l, 60)
    weighted_signal = raw_signal / (1.0 + rel_vol)
    
    # 6. Signal persistence/aggression balance
    # 10d DECAYLINEAR improves responsiveness vs 60d, reducing lag while maintaining stability
    smoothed = DECAYLINEAR(weighted_signal, 10)
    
    # Final cross-sectional rank for B2 projection
    return RANK(smoothed)