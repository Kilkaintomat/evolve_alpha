from __future__ import annotations
import pandas as pd
from helper import EMA, TS_SUM, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for calculation
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 20-day return momentum
    momentum = close / SHIFT(close, 20) - 1
    
    # Calculate relative turnover to capture liquidity shocks
    # Using 60-day window to identify abnormal volume compared to recent history
    avg_turnover = TS_SUM(turnover, 60) / 60
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Combine momentum with abnormal volume to create a volume-weighted alpha
    # This mechanism captures stocks with confirmed trend-following behavior supported by volume
    raw_signal = momentum * abnormal_vol
    
    # Apply EMA to reduce noise and lower signal turnover
    # span=20 captures a consistent intermediate-term regime trend
    smoothed = EMA(raw_signal, 20)
    
    # Use ZSCORE to normalize the signal cross-sectionally for stable ranking
    return ZSCORE(smoothed)