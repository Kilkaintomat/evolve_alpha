from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['turnover'].unstack('secid')
    
    # 1. Price-VWAP Divergence: Measures relative price pressure vs volume-weighted average
    # Using the difference between close and vwap captures intraday liquidity friction
    # Dividing by close normalizes the signal to be cross-sectionally invariant
    price_pressure = (close - vwap) / close
    
    # 2. Abnormal Volume: Captures institutional accumulation/distribution
    # Using a 60-bar rolling mean to define 'normal' volume
    vol_norm = volume / volume.rolling(60, min_periods=40).mean()
    
    # 3. Liquidity-Momentum Signal: Interaction of pressure and abnormal volume
    # Stocks with high price deviation on abnormal volume often exhibit mean reversion
    # or trend continuation depending on the regime; we use correlation to capture this
    raw_signal = CORR(RANK(price_pressure), RANK(vol_norm), 20)
    
    # 4. Temporal Smoothing: Reduce signal turnover to meet fitness regularizer goals
    # Applying DECAYLINEAR to stabilize the signal and reduce daily churn
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # 5. Cross-sectional normalization: Ensuring consistent ranking across the universe
    # Final ZSCORE output ensures the signal is market-neutral and robust
    return ZSCORE(smoothed_signal)