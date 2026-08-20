from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Map pricing and ret inputs for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    r = panel['ret'].unstack('secid')
    # Use the previous close to calculate the overnight gap
    c_prev = SHIFT(c, 1)
    
    # Overnight gap captures sentiment that occurs outside standard trading hours
    # This is a different anomaly than intraday mean reversion
    gap = o - c_prev
    
    # Robust 20-day volatility scaling to normalize signal across different regimes
    # Epsilon prevents division by zero in periods of extremely low volatility
    vol = TS_STD(r, 20) + 1e-9
    
    # Normalize the gap by volatility to ensure a risk-adjusted signal
    raw_signal = gap / vol
    
    # Apply DECAYLINEAR smoothing to enhance signal persistence and reduce turnover
    # A 20-day window balances signal speed with the need to dampen noise
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Return the cross-sectional rank of the signal to ensure stationarity
    # Ranking is robust to outliers and suitable for the long-only simulator
    return RANK(smoothed)