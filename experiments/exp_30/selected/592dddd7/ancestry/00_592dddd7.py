from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume components for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    
    # VWAP deviation anomaly: captures relative buying/selling pressure (microstructure signal)
    # Normalized by the 10-bar mean to ensure stationarity and reduce turnover
    vwap_dev = (close - vwap) / TS_MEAN(vwap, 10)
    
    # Momentum factor: 10-day price momentum scaled by trailing volatility to manage risk and turnover
    # This captures the persistence of returns without the path-dependency noise of cumulative sums
    momentum = (adj_close - TS_MEAN(adj_close, 10)) / TS_STD(adj_close, 10)
    
    # Combine microstructure pressure and momentum into a single cross-sectional signal
    # We use a simple additive combination to balance the two distinct anomalies
    factor = vwap_dev + 0.5 * momentum
    
    return factor