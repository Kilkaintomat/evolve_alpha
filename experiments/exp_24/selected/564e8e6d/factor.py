from __future__ import annotations
import pandas as pd
from helper import SHIFT, DECAYLINEAR, TS_STD
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Capture intraday price pressure
    price_pressure = (close / vwap) - 1
    
    # Capture overnight gap/mean-reversion
    gap = (open_p / SHIFT(close, 1)) - 1
    
    # Normalized volatility using 20-day trailing standard deviation
    vol_norm = 1.0 / (TS_STD(close, 20) + 1e-12)
    
    # Continuous volume change scaling; replaces binary filter to retain magnitude information
    v_delta = (volume - SHIFT(volume, 1)) / (volume + 1e-12)
    
    # Combine components: pressure + gap mean reversion, scaled by volatility and volume change
    # Negative v_delta corresponds to volume contraction events
    raw_signal = (price_pressure - gap) * vol_norm * (-v_delta)
    
    # Apply 63-bar DECAYLINEAR to improve adaptation speed and focus on recent regimes
    # Reducing the window from 126 lowers lag and improves ICIR
    return DECAYLINEAR(raw_signal, 63)