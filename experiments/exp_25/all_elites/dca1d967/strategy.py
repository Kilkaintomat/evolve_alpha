from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN, TS_MAX, TS_MIN
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components as wide frames for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Calculate Parkinson volatility proxy: (ln(high/low))^2 over 60 bars
    # Parkinson range volatility captures intraday price dispersion better than daily returns
    parkinson_vol = (np.log(high / low) ** 2)
    # Smoothed volatility over 60 days to reduce noise
    vol_smooth = SMA_CN(parkinson_vol, 60, 1) 
    # Normalize by turnover to identify stocks where volatility exceeds expected liquidity impact
    # Higher values indicate potential microstructure inefficiencies
    turnover_smooth = SMA_CN(turnover, 60, 1)
    signal = vol_smooth / (turnover_smooth + 1e-9)
    # Rank cross-sectionally to standardize the factor and make it beta-neutral-ready
    return RANK(signal)