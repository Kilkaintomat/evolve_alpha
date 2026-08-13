from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate Amihud-inspired illiquidity: absolute return divided by turnover value
    # Adding 1e-12 to avoid division by zero
    amihud = ret.abs() / (val + 1e-12)
    
    # Normalize by 20-day rolling volatility to identify regime-consistent impact shifts
    # This stabilizes the factor in volatile market phases
    volatility_norm = amihud / (amihud.rolling(20).mean() + 1e-12)
    
    # Apply EMA to enforce persistence and reduce high-frequency noise that drives turnover
    # Decay factor set to 10 as a balance between responsiveness and stability
    smoothed_factor = EMA(volatility_norm, 10)
    
    # Final cross-sectional ranking to standardize the signal for the long-short book
    return RANK(smoothed_factor)