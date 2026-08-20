from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate relative intra-day price position: where the close sits in the high-low range
    # Using 1e-6 epsilon to prevent division by zero in flat ranges
    range_val = (c - lo) / (h - lo + 1e-6)
    
    # Incorporate relative volume (volume / rolling mean of volume) as a proxy for liquidity bias
    # Using a 20-bar window for liquidity normalization
    vol_ratio = v / v.rolling(20, min_periods=10).mean()
    
    # Combine price range with volume pressure to capture liquidity-informed price trends
    combined = range_val * vol_ratio
    
    # Apply DECAYLINEAR smoothing (60 days) to lower turnover and improve autocorrelation
    # This reduces signal noise and enhances persistence
    smoothed = DECAYLINEAR(combined, 60)
    
    # Apply cross-sectional ZSCORE to ensure factors are comparable across the cross-section
    # This centers the factor and improves robustness to market-wide shifts
    return ZSCORE(smoothed)