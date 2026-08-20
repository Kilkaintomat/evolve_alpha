from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and vwap to capture liquidity pressure
    c = panel["adj_close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Calculate price deviation from VWAP to measure liquidity-driven intraday pressure
    # A negative deviation (close < vwap) often predicts a reversal in short-term liquid names
    liquidity_pressure = (vwap - c) / (c + 1e-9)
    
    # Smooth the signal using a 10-bar linear decay to increase signal persistence
    # This reduces daily turnover and improves rank autocorrelation
    smoothed_pressure = DECAYLINEAR(liquidity_pressure, 10)
    
    # Normalize across the cross-section to ensure stable factor dispersion
    # ZSCORE helps in maintaining a consistent signal distribution over time
    return ZSCORE(smoothed_pressure)