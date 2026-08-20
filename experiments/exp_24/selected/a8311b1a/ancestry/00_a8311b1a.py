from __future__ import annotations
import pandas as pd
from helper import TS_SUM, DECAYLINEAR, SHIFT
from seed_pools.ops import GREATER
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components as wide DataFrames
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    # Calculate intraday price pressure (Close/VWAP - 1)
    price_pressure = (close / vwap) - 1
    # Calculate Parkinson range for volatility normalization (avoid div-by-zero)
    vol_norm = 1.0 / ((high / low).rolling(window=5, min_periods=1).mean() + 1e-12)
    # Compute daily volume change
    v_delta = volume - SHIFT(volume, 1)
    # Combine volume, price pressure, and volatility normalization
    # GREATER(-v_delta, 0) captures volume-contraction events
    raw_signal = GREATER(-v_delta, 0.0) * price_pressure * vol_norm
    # Apply DECAYLINEAR over a 126-bar window to reduce turnover and focus on recency
    return DECAYLINEAR(raw_signal, 126)