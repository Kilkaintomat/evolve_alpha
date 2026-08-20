from __future__ import annotations
import pandas as pd
from helper import IMAX, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required inputs for the new mechanism
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Calculate IMAX position as a base signal representing recent high-price trend strength
    # Use 20-day window to balance recency and persistence
    base_imax = IMAX(h, 20) / 20
    
    # Calculate price-volume deviation (Close vs VWAP) to capture microstructure pressure
    # This adds a liquidity-aware component to the momentum signal
    price_volume_anomaly = (c / v) - 1.0
    
    # Combine base signal with the anomaly
    # Smoothing the combined signal using DECAYLINEAR to reduce daily noise and churn
    # Window of 10 bars for decay provides sufficient persistence while remaining responsive
    signal = base_imax * price_volume_anomaly
    
    return DECAYLINEAR(signal, 10)