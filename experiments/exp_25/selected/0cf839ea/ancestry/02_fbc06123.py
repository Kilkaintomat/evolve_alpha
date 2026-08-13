from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data from wide panels
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Capture overnight gaps as a proxy for overnight information diffusion
    # This provides orthogonal signal to intraday pressure
    gap = (o / (prev_c + 1e-9)) - 1
    
    # Calculate VWAP pressure: the deviation of price from volume-weighted average
    # High absolute deviation indicates potential mean-reversion opportunity
    pressure = (c - vwap) / (c + 1e-9)
    
    # Combine the gap and pressure signals, weighted by turnover to ensure only
    # liquid, high-conviction moves are captured
    # We add 1e-9 to avoid division issues; multiplication acts as a signal gate
    raw_signal = gap * pressure * turnover
    
    # Apply non-linear transformation to dampen the influence of extreme outliers
    # This makes the factor more robust across different volatility regimes
    dampened = np.sign(raw_signal) * np.log(np.abs(raw_signal) + 1.0)
    
    # Use DECAYLINEAR for better responsiveness than simple SMA
    # 20-bar lookback captures medium-term microstructure persistence
    # This balances turnover reduction with information decay
    smoothed = DECAYLINEAR(dampened, 20)
    
    # Normalize cross-sectionally to ensure the signal is comparable across stocks
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)