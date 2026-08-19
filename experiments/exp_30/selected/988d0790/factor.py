from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to wide panels
    # Using volume to weight the pressure and vwap for institutional flow proxy
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted divergence of price from vwap
    # This captures the 'pressure' of institutional buying/selling against average execution
    # We add a small epsilon to volume to prevent division by zero in low liquidity periods
    divergence = (c - vwap) / (c + 1e-9)
    weighted_pressure = divergence * vol
    
    # Apply a 20-bar EMA to the pressure signal to smooth out idiosyncratic noise
    # and improve signal persistency, addressing the high turnover and jitter issues
    smoothed_signal = EMA(weighted_pressure, 20)
    
    # Use ZSCORE for a cross-sectional ranking that is robust to scale variations
    # and provides a continuous signal suitable for the portfolio optimizer
    return ZSCORE(smoothed_signal)