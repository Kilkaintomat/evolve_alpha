from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SMA_CN, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate Abnormal Volume: (V - SMA(V, 20)) / SMA(V, 20)
    # Captures liquidity shocks that precede price reversals
    avg_v = SMA_CN(v, 20, 1)
    abnormal_v = (v - avg_v) / (avg_v + 1e-9)
    
    # Calculate Intraday Price Pressure: (Close - VWAP) / Close
    # Negative values indicate selling pressure relative to the day's average execution price
    price_pressure = (c - vwap) / (c + 1e-9)
    
    # Combine into a composite liquidity-momentum signal
    # We use negative pressure to mean reversion (if price is below vwap, expected to revert up)
    raw_signal = -1.0 * abnormal_v * price_pressure
    
    # Normalize across the cross-section to stabilize weights
    # Use RANK to keep the signal bounded and robust against outliers
    return RANK(raw_signal)