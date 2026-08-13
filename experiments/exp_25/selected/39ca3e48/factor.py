from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for liquidity imbalances
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # Normalize components cross-sectionally to ensure equal contribution
    # Limits outlier influence on the combined signal
    z_pressure = ZSCORE(pressure)
    z_gap = ZSCORE(gap)
    
    # 3. Combine components into a unified signal
    # We add them together to mix the intraday and overnight information
    combined = z_pressure + z_gap
    
    # 4. Smooth using DECAYLINEAR to reduce noise
    # This maintains a shorter information horizon compared to EMA/TS_MEAN
    smoothed = DECAYLINEAR(combined, 15)
    
    # Return the ranked cross-section
    # RANK ensures we focus on the relative performance ordering
    return RANK(smoothed)