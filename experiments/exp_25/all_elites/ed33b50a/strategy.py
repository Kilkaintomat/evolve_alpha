from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_SUM, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for microstructure analysis
    close = panel['close'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate raw 60-bar momentum
    momentum = adj_close / adj_close.shift(60) - 1
    
    # Calculate trend consistency via volume-weighted turnover
    # High turnover relative to average indicates interest; low turnover indicates stagnation
    avg_turnover = turnover.rolling(60).mean()
    liquidity_weight = turnover / (avg_turnover + 1e-9)
    
    # Combine momentum with liquidity context to prioritize robust trends
    # ZSCORE forces cross-sectional comparability, replacing brittle boolean logic
    factor = ZSCORE(momentum) * ZSCORE(liquidity_weight)
    
    # Apply EMA smoothing to increase signal persistence and lower churn
    # Decay of 0.1 balances historical trend with recent microstructure shocks
    smoothed_factor = EMA(factor, 10)
    
    # Return ranked factor to ensure neutral long-only delivery
    return RANK(smoothed_factor)