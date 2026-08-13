from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack relevant price and volume data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate TrueRange to measure daily volatility intensity
    # Using rolling 60-bar window as per stability requirements
    tr = np.maximum(h - l, np.maximum(np.abs(h - SHIFT(c, 1)), np.abs(l - SHIFT(c, 1))))
    
    # Create a directional bias component using the vwap-close gap
    # This filters volatility by the direction of intra-day price pressure
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # Combine volatility with price pressure to identify directional volatility regimes
    # The interaction captures if price is moving away from the volume-weighted average
    raw_signal = TS_MEAN(tr * price_pressure, 60)
    
    # Return ZSCORE to normalize the signal cross-sectionally,
    # ensuring that the ranking remains stable and less sensitive to individual security scale
    return ZSCORE(raw_signal)