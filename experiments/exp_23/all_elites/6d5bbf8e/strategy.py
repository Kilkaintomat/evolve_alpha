from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and liquidity components for signal construction
    vw = panel['vwap'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    o = panel['open'].unstack('secid')
    vol = panel['turnover'].unstack('secid')
    
    # 1. VWAP bias relative to Close, weighted by trading volume (turnover)
    # This captures price pressure relative to the average intraday execution price
    vwap_bias = (vw / c) * vol
    
    # 2. Add overnight gap component
    # Captures non-continuous returns, giving the signal an intraday and overnight dimension
    gap = (o / c_prev) - 1
    
    # 3. Combine signals and apply 30-day DECAYLINEAR smoothing
    # Smoothing reduces high signal churn (high_turnover_ann) and improves rank stability
    raw_signal = vwap_bias + gap
    smoothed_signal = DECAYLINEAR(raw_signal, 30)
    
    # 4. Final cross-sectional ranking to standardize for the long-only book
    # RANK ensures robustness against outliers and consistent cross-sectional positioning
    return RANK(smoothed_signal)