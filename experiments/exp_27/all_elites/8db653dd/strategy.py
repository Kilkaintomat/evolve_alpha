from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Price Wick Metric: Replace brittle GREATER with continuous distance
    # Measures the upper wick as a proportion of total range to isolate selling pressure
    range_val = (high - low) + 1e-12
    wick_ratio = (high - np.maximum(open_p, close)) / range_val
    
    # 2. Volume Conditioning: Amplify signals during high relative turnover periods
    # Captures institutional liquidity flow as a proxy for signal validity
    rel_vol = volume / volume.rolling(20).mean()
    raw_signal = wick_ratio * rel_vol
    
    # 3. Temporal smoothing: DECAYLINEAR reduces churn significantly
    # A 40-bar window provides enough persistence to survive the T+1 fill lag
    smoothed = DECAYLINEAR(raw_signal, 40)
    
    # 4. Continuous ranking and normalization
    # ZSCORE ensures the factor is standard normal for the beta-neutral projection
    return ZSCORE(RANK(smoothed))