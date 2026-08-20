from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and range data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
    # Measures intraday microstructure noise; ZSCORE centers/scales to prevent ratio instability
    parkinson = ZSCORE(np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2)))
    
    # Decomposition: Overnight gap and Intraday displacement
    # Captures different institutional behavior patterns across the day
    gap = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    
    # Signal: Combine gap and intraday movement, weighted by price displacement efficiency
    # Trends that occur with lower relative range volatility are prioritized
    raw_signal = (gap.abs() + intraday.abs()) / (parkinson.abs() + 0.1)
    
    # Apply EMA smoothing to reduce daily churn and transaction costs
    # Window 10 provides faster alpha capture compared to previous 20-bar window
    smoothed = EMA(raw_signal, 10)

    # Final normalization by cross-sectional ZSCORE to ensure the signal
    # is robust to scale and has unit cross-sectional variance.
    return ZSCORE(smoothed)