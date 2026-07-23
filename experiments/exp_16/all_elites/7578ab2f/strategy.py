from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for liquidity and price pressure measurement
    turnover = panel['turnover'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate Abnormal Turnover: current turnover relative to its long-term average
    # This highlights sudden interest or volume exhaustion cycles
    avg_turnover = EMA(turnover, 60)
    abnormal_vol = (turnover / (avg_turnover + 1e-9)) - 1.0
    
    # Measure VWAP divergence from price as a proxy for institutional intraday pressure
    # If price > vwap, buyers are paying a premium; if price < vwap, sellers are aggressive
    price_pressure = (close - vwap) / (vwap + 1e-9)
    
    # Combine the two components to capture volume-backed price intensity
    # We use a 60-day EMA to ensure the signal remains smooth and low-turnover
    # The interaction of high turnover and price-VWAP deviation serves as a proxy for liquidity shocks
    raw_factor = abnormal_vol * price_pressure
    
    # Apply heavy smoothing to ensure rank stability and control turnover
    # EMA with 40-day window satisfies the slow/smooth requirement
    return EMA(raw_factor, 40)