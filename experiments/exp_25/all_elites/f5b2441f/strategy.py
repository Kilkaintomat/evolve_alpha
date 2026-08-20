from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base price data for calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate microstructure components
    # Overnight gap (close-open) and intraday return (open-close)
    overnight_gap = (c - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)
    
    # Execution pressure proxy (close vs vwap)
    exec_pressure = (c - vwap) / (vwap + 1e-9)
    
    # Combine components with liquidity weighting (turnover)
    # Smoothed with EMA to reduce turnover and extend horizon
    raw_signal = (overnight_gap + intraday_ret + exec_pressure) * v
    smoothed_signal = EMA(raw_signal, 5)
    
    # Normalize across the cross-section to stabilize ranking
    return ZSCORE(smoothed_signal)