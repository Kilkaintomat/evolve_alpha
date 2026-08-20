from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and microstructure data
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # 1. Momentum component: 30-day mean of up-days (from Parent 1)
    # Captures long-term trend persistence
    up = (c > SHIFT(c, 1)).astype(float)
    momentum = TS_MEAN(up, 30)
    
    # 2. Microstructure component: Volatility-normalized VWAP/Close divergence
    # Divergence from VWAP is an effective short-term reversal signal
    divergence = (c - v) / (c + 1e-9)
    vol = TS_STD(r, 60) # Longer 60-day window for more robust normalization
    reversal = -divergence / (vol + 1e-9)
    
    # 3. Composite signal: Blend momentum and reversal
    # Using a decay-weighted SMA to reduce signal turnover (autocorr control)
    # Momentum provides the trend floor, reversal provides microstructure edge
    raw_alpha = 0.5 * momentum + 0.5 * reversal
    
    # 4. Final smoothing to minimize signal churn (turnover regularization)
    # SMA_CN ensures the factor has memory, reducing execution costs
    return SMA_CN(raw_alpha, 10, 1)