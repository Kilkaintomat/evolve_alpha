from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure signal calculation
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate intraday volatility proxy using the normalized High-Low range
    # This filters out signals during high-volatility, low-information periods
    range_vol = (h - l) / (c + 1e-9)
    
    # Calculate VWAP deviation: (AdjClose - VWAP) / VWAP
    # This captures price pressure relative to the average execution price
    vwap_dev = (c - vwap) / (vwap + 1e-9)
    
    # Apply volatility scaling to normalize the pressure signal
    # This penalizes high-variance, unstable movements, promoting more reliable signals
    norm_pressure = vwap_dev / (range_vol.rolling(20).mean() + 1e-9)
    
    # Apply longer-term linear decay to reduce daily churning and turnover costs
    # This aligns the decay horizon with the 60-bar liquidity window requirement
    smoothed_signal = DECAYLINEAR(norm_pressure, 60)
    
    # Return the cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)