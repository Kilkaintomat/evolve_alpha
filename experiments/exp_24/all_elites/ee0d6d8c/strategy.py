from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core fields to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate microstructure flow factor: difference between price and VWAP
    # This captures price pressure relative to institutional execution prices
    price_pressure = (c - vwap) / (vwap + 1e-9)
    
    # Calculate abnormal volume activity to filter high-conviction events
    # Using a 20-bar rolling mean of turnover to identify relative spikes
    avg_turnover = TS_MEAN(turnover, 20)
    abnormal_vol = turnover / (avg_turnover + 1e-9)
    
    # Combine price pressure with volume intensity to identify potential reversals
    # Negative correlation between price-vwap spread and volume suggests exhaustion
    raw_signal = -1 * price_pressure * abnormal_vol
    
    # Smooth the signal with a medium-term EMA to enhance signal decay horizon
    # and reduce sensitivity to daily execution noise
    smoothed_signal = EMA(raw_signal, 10)
    
    # Apply cross-sectional ranking to normalize signal across the universe
    # and abstain from illiquid or unranked names per the harness requirements
    return RANK(smoothed_signal)