from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking essential price and volume metrics for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate intraday microstructure pressure: (Close - VWAP) relative to daily range
    # This captures whether buyers or sellers dominated the execution price
    # We use a 1e-9 epsilon to prevent division by zero in flat range days
    rng = (h - l).replace(0.0, np.nan).fillna(method='ffill')
    pressure = (c - vw) / (rng + 1e-9)
    
    # Normalize pressure by intraday volatility (High - Low) / Close
    # This serves as a filter: high-volatility, noisy days are penalized
    # This stabilizes the ranking and targets better risk-adjusted returns
    vol_norm = (h - l) / (c + 1e-9)
    signal = pressure / (vol_norm + 1e-9)
    
    # Smooth the signal with a 60-bar linear decay to improve autocorrelation
    # This addresses the high turnover penalty observed in the parent metrics
    smoothed = DECAYLINEAR(signal, 60)
    
    # Return the ranking of the smoothed, volatility-adjusted execution pressure
    return RANK(smoothed)