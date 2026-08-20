from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume from the panel
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Calculate Parkinson Range Volatility (PRV) for robust intraday noise estimation
    # Using 20-day rolling window to normalize price movement intensity
    prv = (np.log(h / l) ** 2 / (4 * np.log(2)))
    vol_norm = prv.rolling(window=20).mean().pow(0.5)
    
    # 60-day Stochastic channel position to capture persistent mean-reversion/trend tendencies
    # Normalizing by volatility improves stability during high-noise market periods
    t_max = TS_MAX(h, 60)
    t_min = TS_MIN(l, 60)
    channel_width = (t_max - t_min)
    
    # Signal: where the price sits relative to the channel, weighted by inverse volatility
    # The denominator 1e-12 ensures numerical stability for stagnant price series
    raw_signal = (c - t_min) / (channel_width + 1e-12)
    norm_signal = raw_signal / (vol_norm + 1e-9)
    
    # Perform cross-sectional ranking to standardize the signal for the long-only book
    ranked_signal = RANK(norm_signal)
    
    # Smoothing with DECAYLINEAR (20-day) to reduce signal turnover and regularizer impact
    # This balances the need for recent price info with the costs of frequent re-shuffling
    return DECAYLINEAR(ranked_signal, 20)