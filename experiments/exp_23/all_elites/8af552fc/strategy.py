from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and macro signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # Capture micro-liquidity anomaly: price deviation from VWAP
    # Institutional volume pressure often pushes price away from daily average
    micro_signal = (close / vwap) - 1
    
    # Capture macro-regime trend using BRENT as a proxy for regional risk
    # Using a 20-day trend to condition the ranking
    brent_trend = (brent / brent.shift(20)) - 1
    
    # Combine microstructure signal with macro-regime conditioning
    # This creates a non-momentum style mechanism
    raw_signal = micro_signal * brent_trend
    
    # Apply DECAYLINEAR to reduce noise and improve responsiveness
    # Window of 5 bars captures short-term microstructure shifts
    smoothed_signal = DECAYLINEAR(raw_signal, 5)
    
    # Normalize cross-sectionally to ensure stability for long-only ranking
    # RANK ensures we focus on ordinal positioning rather than magnitude volatility
    return RANK(smoothed_signal)