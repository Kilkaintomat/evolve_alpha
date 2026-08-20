from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Parkinson range as a robust volatility proxy to scale signal intensity
    # Parkinson range is less sensitive to outliers than standard deviation
    parkinson_vol = np.log(h / l) ** 2 / (4 * np.log(2))
    
    # Capture liquidity-weighted price trends over a 20-bar horizon
    # This targets information diffusion speed rather than raw price persistence
    price_diff = c - SHIFT(c, 20)
    signal_raw = price_diff * v
    
    # Normalize by volatility to ensure signal stability in high-variance regimes
    # Using a 20-bar rolling window to ensure structural consistency
    vol_scaled = signal_raw / (TS_STD(parkinson_vol, 20) + 1e-9)
    
    # Apply DECAYLINEAR to smooth the signal over time, reducing turnover
    # This targets the high signal turnover found in previous iterations
    smoothed_signal = DECAYLINEAR(vol_scaled, 20)
    
    # Final cross-sectional ranking to ensure robust portfolio construction
    # ZSCORE standardizes the output across the cross-section per bar
    return ZSCORE(smoothed_signal)