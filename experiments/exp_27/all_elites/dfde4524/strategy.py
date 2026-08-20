from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_SUM, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume components
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 1-day returns for reversal signal
    returns = close.pct_change(fill_method=None)
    
    # Calculate relative turnover to normalize signal intensity
    # High turnover relative to moving average indicates liquidity-driven noise
    avg_turnover = turnover.rolling(30).mean()
    rel_turnover = turnover / (avg_turnover + 1e-9)
    
    # Volume-weighted reversal signal: punish returns that occur with abnormal volume
    # This suppresses high-churn, high-liquidity noise
    signal = -returns / (rel_turnover + 0.1)
    
    # Smooth the signal to target a lower turnover profile
    # EMA with 25-day horizon balances responsiveness and stability
    smoothed = EMA(signal, 25)
    
    # Final cross-sectional normalization to ensure suitability for beta-neutral projection
    # RANK is used to maintain a stable distribution of values for the long-short book
    return RANK(smoothed)