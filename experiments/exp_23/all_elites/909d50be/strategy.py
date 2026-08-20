from __future__ import annotations
import pandas as pd
from helper import IMAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume data from panel
    high = panel['high'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate the recency of the 30-bar high (Aroon-style indicator)
    # Window set to 30 to align with improved information decay horizon
    imax_signal = IMAX(high, 30) / 30.0
    
    # Calculate relative volume to proxy for breakout confirmation
    # We use a 60-bar lookback for average volume to filter liquidity regimes
    avg_vol = TS_MEAN(volume, 60)
    relative_vol = volume / (avg_vol + 1e-9)
    
    # Combine the breakout recency with volume confirmation
    # This ensures signals are only strong when liquid interest supports them
    raw_factor = imax_signal * relative_vol
    
    # Apply EMA smoothing to the signal to decrease signal turnover
    # Smoothing parameter of 0.2 provides inertia to prevent daily reshuffling
    smoothed_factor = EMA(raw_factor, 5)
    
    return smoothed_factor