from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorization
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Multi-scale Microstructure Exhaustion: Close vs VWAP
    # Capture short-term exhaustion (1d) versus medium-term (5d) to improve IC
    pressure_1d = (c - v) / (turnover + 1e-6)
    pressure_5d = (c.rolling(5).mean() - v.rolling(5).mean()) / (turnover.rolling(5).mean() + 1e-6)
    
    # 2. Volume-weighted reversal component
    # Use volume to condition the reversal effect; high volume reversals are more meaningful
    vol_weight = turnover / turnover.rolling(20).mean()
    reversal = -ret * vol_weight
    
    # 3. Composite Alpha Generation
    # Rank-standardized components ensure balanced cross-sectional influence
    raw_alpha = RANK(pressure_1d) + RANK(pressure_5d) + RANK(reversal)
    
    # 4. Temporal Smoothing
    # Increased to 35-bar EMA to match observed signal decay and reduce turnover costs
    smoothed_alpha = EMA(raw_alpha, 35)
    
    # 5. Final Cross-sectional Rank
    # Enforces stationarity and keeps the distribution well-behaved for projection
    return RANK(smoothed_alpha)