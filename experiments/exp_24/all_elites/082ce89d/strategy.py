from __future__ import annotations
import pandas as pd
from helper import ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure modeling
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate Amihud illiquidity proxy: |Return| / Volume
    # This captures the price impact per unit of volume, a proxy for liquidity risk.
    # We add a small epsilon to volume to avoid division by zero.
    amihud = ret.abs() / (vol + 1e-6)
    
    # Apply a 20-day trailing mean to smooth the liquidity signal
    # This prevents short-term microstructure noise from causing excessive turnover.
    smoothed_illiquidity = amihud.rolling(20).mean()
    
    # Volatility normalization: divide by 20-day return standard deviation
    # This penalizes names with purely volatility-driven return spikes,
    # aligning with the goal of improving the Martin ratio and drawdown consistency.
    vol_norm = ret.rolling(20).std()
    
    # Calculate the normalized factor: (Illiquidity / Volatility)
    # We want to identify names where liquidity impact is high relative to their vol.
    factor = smoothed_illiquidity / (vol_norm + 1e-8)
    
    # Cross-sectional ZSCORE to ensure the factor is centered and scale-invariant
    # This stabilizes the ranking across different market regimes.
    return ZSCORE(factor)