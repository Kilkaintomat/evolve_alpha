from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract relevant price and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate microstructure signal: distance from VWAP represents exhaustion or demand
    # We use (close/vwap - 1) as a measure of short-term price pressure relative to liquidity
    vwap_dist = (c / v) - 1
    
    # Calculate overnight gap as a secondary signal component
    gap = (c / o) - 1
    
    # Combine signals: weight the microstructure pressure more heavily to capture liquidity-based reversals
    raw_signal = 0.7 * RANK(vwap_dist) + 0.3 * RANK(gap)
    
    # Smooth the signal to reduce turnover and align with information decay (approx 19 bars)
    # DECAYLINEAR reduces sensitivity to single-day noise and lowers turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Return the rank of the smoothed signal to ensure cross-sectional neutrality
    return RANK(smoothed_signal)