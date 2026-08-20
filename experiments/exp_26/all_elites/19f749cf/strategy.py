from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Microstructure pressure factor: (VWAP - Close) / VWAP normalized via ZSCORE.
    Captures end-of-day price deviations from volume-weighted averages, acting as a reversal signal.
    """
    # Extract prices and volume-weighted averages
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate relative price deviation from VWAP (Microstructure Pressure)
    # A positive value implies close > vwap, potentially indicating buying exhaustion or liquidity pressure
    pressure = (vwap - close) / (vwap + 1e-12)
    
    # Apply EMA to smooth the daily signal and reduce turnover/noise
    smoothed_pressure = EMA(pressure, 5)
    
    # Perform cross-sectional normalization to ensure stable ranking across the 50-stock pool
    return ZSCORE(smoothed_pressure)