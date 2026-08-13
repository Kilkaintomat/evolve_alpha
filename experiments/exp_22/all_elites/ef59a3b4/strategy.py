from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure signaling
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate relative volume to identify liquidity-driven price pressure
    # Abnormal volume acts as a filter for price persistence
    rel_vol = v / TS_MEAN(v, 20)
    
    # Use overnight gap as a fast-signal component to capture microstructure noise
    # This provides a non-momentum source of alpha
    gap = (o - c.shift(1)) / c.shift(1)
    
    # Calculate volume-weighted price intensity via VWAP/Close ratio
    # This identifies if trade flow is pushing prices away from the mean
    price_pressure = (vwap / c) - 1
    
    # Combine microstructure features with smoothing to control turnover
    # Using DECAYLINEAR over 20 bars to ensure signal stability
    combined_signal = DECAYLINEAR(rel_vol * price_pressure + gap, 20)
    
    # Final cross-sectional ranking to produce the alpha factor
    # This aligns the factor distribution for the long-only book
    return RANK(combined_signal)