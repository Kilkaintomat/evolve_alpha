from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics as wide frames
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate the price deviation from VWAP as a microstructure pressure signal
    # High deviation relative to price suggests liquidity imbalances
    price_pressure = (c - vwap) / c
    
    # Weight the pressure by turnover to filter for high-conviction moves
    # Only liquid moves represent genuine information diffusion
    signal = price_pressure * turnover
    
    # Smooth the signal to reduce noise and improve information horizon
    # A 20-day mean captures trend-like microstructure persistence
    smoothed_signal = TS_MEAN(signal, 20)
    
    # Normalize the factor cross-sectionally to ensure comparability across assets
    # This prevents high-volatility stocks from dominating the ranking arbitrarily
    return ZSCORE(smoothed_signal)