from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorization
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure Exhaustion: Close vs VWAP
    # Measures intraday price pressure; normalized by daily turnover to focus on liquid conviction
    # Adding 1e-6 prevents division by zero
    pressure = (c - v) / (turnover + 1e-6)
    
    # 2. Overnight Gap: Structural micro-drift
    # Captures overnight news-sentiment impact
    gap = (panel['open'].unstack('secid') / c.shift(1)) - 1.0
    
    # 3. Aggressive Rank normalization
    # Reduces sensitivity to outliers in the distribution of pressure/gap scores
    rank_pressure = RANK(pressure)
    rank_gap = RANK(gap)
    
    # 4. Composite Alpha Generation
    # Summation of rank-based components ensures equal cross-sectional weighting
    raw_alpha = rank_pressure + rank_gap
    
    # 5. Temporal Smoothing
    # 20-bar EMA provides a balance between responsiveness and turnover reduction
    # This is tuned to the observed decay horizon of 14-18 bars to avoid signal staleing
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # 6. Final Cross-sectional Rank
    # Enforces stationarity and keeps the signal distribution well-behaved for later projection
    return RANK(smoothed_alpha)