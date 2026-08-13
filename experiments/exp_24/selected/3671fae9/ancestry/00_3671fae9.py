from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate intraday volatility range with floor to prevent division by zero
    rng = (h - lo).replace(0.0, np.nan)
    
    # Volume-weighted intraday price pressure (Parent 1 mechanism improved)
    pressure = (((c - lo) - (h - c)) / rng) * v
    
    # Normalize by trailing standard deviation to penalize high-volatility instability (Insight: Martin ratio improvement)
    vol_norm = pressure / TS_STD(pressure, 20).replace(0.0, np.nan)
    
    # Apply persistence-oriented smoothing using decay linear operator (Insight: Signal persistence)
    smoothed_signal = DECAYLINEAR(vol_norm, 20)
    
    # Liquidity filter: dampen noise in names with unstable turnover (Insight: Style correlation management)
    liquidity_filter = 1.0 / (turnover + 0.001)
    
    # Combine into a final rank-based factor
    # The composition balances intraday price pressure against liquidity-weighted trends
    final_factor = SCALE(RANK(smoothed_signal * liquidity_filter))
    
    return final_factor