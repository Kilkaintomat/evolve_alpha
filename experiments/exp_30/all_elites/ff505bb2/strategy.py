from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Amihud Illiquidity: |ret| / volume_rubles
    # Captures liquidity frictions which are distinct from pure volatility
    # Replace zero values in value to avoid division by zero
    amihud = ret.abs() / val.replace(0, 1e-6)
    
    # Abnormal volume: current volume relative to 60-bar average
    # Helps confirm liquidity-driven price discovery
    avg_vol = vol.rolling(60).mean()
    abnormal_vol = vol / avg_vol.replace(0, 1e-6)
    
    # Combine liquidity friction and volume intensity
    # High illiquidity and low/abnormal activity often precedes mean reversion
    raw_signal = -1.0 * amihud * abnormal_vol
    
    # Apply DECAYLINEAR to smooth signal and ensure persistence
    # Reduces churn and improves execution stability compared to raw EMA
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Return the ranked signal to provide a continuous cross-sectional ordering
    return RANK(smoothed_signal)