from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price/volume components for microstructure analysis
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate price deviation from VWAP (execution pressure proxy)
    # Use decay to ensure the signal is not just daily noise
    price_pressure = DECAYLINEAR(c / vw - 1, 20)
    
    # Calculate range-based volatility (Parkinson-like proxy)
    # High range relative to mean price often signals high microstructure friction
    vol_range = DECAYLINEAR((h - l) / c, 20)
    
    # Combine into a single alpha factor, Z-scoring for cross-sectional stability
    # We prefer stocks with anomalous relative pressure against volume-weighted average price
    # and filter for volatility regimes to avoid erratic churn
    signal = ZSCORE(price_pressure) - 0.5 * ZSCORE(vol_range)
    
    return signal