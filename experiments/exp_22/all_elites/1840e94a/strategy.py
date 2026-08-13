from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for liquidity-based factor construction
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate absolute return to volume ratio (Amihud-style impact proxy)
    # We use a small epsilon to avoid division by zero
    impact = ret.abs() / (val + 1e6)
    
    # Normalize impact by trailing volatility to focus on idiosyncratic risk components
    vol = TS_STD(ret, 20)
    factor = impact / (vol + 1e-4)
    
    # Apply temporal smoothing to reduce turn-over and improve signal stability
    # DECAYLINEAR reduces the impact of current noise and prevents rapid position flipping
    smoothed_factor = DECAYLINEAR(factor, 10)
    
    # Normalize cross-sectionally to ensure the factor ranks are comparable across time
    # ZSCORE forces the factor to have mean 0 and std 1, preventing runaway ranking behavior
    return ZSCORE(smoothed_factor)