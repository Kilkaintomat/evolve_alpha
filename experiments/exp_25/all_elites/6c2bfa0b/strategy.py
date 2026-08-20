from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume base features for microstructure analysis
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate a daily Parkinson-like volatility proxy (high-low range)
    # This captures structural volatility independent of raw return direction
    range_vol = np.abs(h - l) + 1e-9
    
    # Compute a liquidity-to-volatility ratio (Amihud-inspired signal)
    # High turnover relative to range indicates price-taking pressure
    illiquidity_proxy = v / range_vol
    
    # Calculate short-term price momentum to identify directional pressure
    # Using a 5-day window to focus on faster microstructure reactions
    price_chg = c - c.shift(5)
    
    # Combine liquidity-proxy with short-term price trend interaction
    # Interaction term: (v/vol) * sign(price_chg) highlights high-impact moves
    raw_signal = illiquidity_proxy * np.sign(price_chg)
    
    # Apply DECAYLINEAR smoothing (20-bar) to improve rank stability and reduce turnover
    # This combats the high-churn property of the previous OHLC factor
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Cross-sectional ZSCORE standardizes the signal, neutralizing cross-sectional outliers
    # This supports a consistent ranking for long-only book construction
    return ZSCORE(smoothed_signal)