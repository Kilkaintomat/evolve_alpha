from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, SCALE, EMA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and ensure they are cross-sectionally aligned
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate intraday price pressure: (Close-Low) - (High-Close) / (High-Low)
    # This captures the direction of price movement relative to the daily range
    rng = (h - lo).replace(0.0, np.nan)
    price_pressure = ((c - lo) - (h - c)) / rng
    
    # Normalize volume by its trailing 20-day average to create a relative liquidity factor
    # This prevents spikes in volume from creating excessive outliers
    v_norm = v / SMA_CN(v, 20, 1)
    
    # Combine pressure with relative volume and scale cross-sectionally
    # We use rank to ensure the signal is robust to outliers in volatility
    raw_signal = RANK(price_pressure * v_norm)
    
    # Apply EMA smoothing to reduce signal turnover and improve persistence
    # This forces the factor to be more stable over time, reducing transaction costs
    smoothed_signal = EMA(raw_signal, 20)
    
    # Return the scaled signal for cross-sectional ranking
    return SCALE(smoothed_signal)