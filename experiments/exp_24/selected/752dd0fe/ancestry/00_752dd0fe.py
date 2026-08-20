from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracted price and volume data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate volume-weighted price divergence (Close vs VWAP)
    # This captures short-term price pressure not captured by plain returns
    divergence = (c - v) / v
    
    # Compute rolling volatility of range (Parkinson-like proxy)
    # This scales signal confidence: higher volatility reduces signal weight
    range_vol = TS_MEAN((h - l) / c, 20)
    
    # Compute smoothed divergence to maintain trend but reduce noise
    # Using 20-day mean to align with information horizon
    smoothed_div = TS_MEAN(divergence, 20)
    
    # Normalize by volatility and rank cross-sectionally
    # Inverse volatility weighting penalizes high-variance regimes
    factor = smoothed_div / (range_vol + 1e-9)
    
    # Return the ranked cross-sectional factor
    return RANK(factor)