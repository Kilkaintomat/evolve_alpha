from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary data series: adjusted prices, volume, and macro context
    c = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    fx = panel["usdrub"].unstack("secid")
    
    # Calculate 20-day returns as a proxy for trend momentum
    ret20 = c.pct_change(20)
    
    # Calculate abnormal volume as the ratio of volume to its 60-day trend
    # This captures deviations in liquidity intensity
    vol_norm = v / TS_MEAN(v, 60)
    
    # Create a liquidity-weighted momentum signal
    # This forces the signal to prioritize stocks where momentum is supported by turnover
    signal = ret20 * vol_norm
    
    # Incorporate macro sensitivity: compute the trend in FX to capture systemic exposure
    # We use a simple 20-bar FX trend to tilt the rankings
    fx_trend = (fx / TS_MEAN(fx, 20)) - 1.0
    
    # Combine the core momentum-liquidity signal with the macro-tilt
    # Using ZSCORE ensures the combined factor is cross-sectionally aligned
    combined_factor = ZSCORE(signal) + ZSCORE(fx_trend)
    
    # Final cross-sectional ranking to ensure the output is a stable alpha factor
    return RANK(combined_factor)