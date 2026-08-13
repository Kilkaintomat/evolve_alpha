from __future__ import annotations
import pandas as pd
from helper import SMA_CN, TS_STD, IMAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Calculate raw breakout recency (IMAX) over 30 days to capture recent highs
    # then scale by relative volume to filter for high-conviction breakouts
    rel_vol = v / SMA_CN(v, 60, 2)
    breakout = IMAX(h, 30) / 30 * rel_vol
    
    # Normalize by trailing volatility (20-day std) to penalize overextended stocks
    # and prioritize smooth, lower-volatility trends
    vol_norm = breakout / (TS_STD(c, 20) + 1e-12)
    
    # Apply heavy smoothing using longer horizons (21, 63) to reduce signal churn
    # This stabilizes the factor ranking and reduces turnover-related penalties
    return SMA_CN(vol_norm, 21, 2) - SMA_CN(vol_norm, 63, 2)