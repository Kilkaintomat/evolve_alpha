from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Structural Trend: 252-day return relative to volatility
    # Captures long-term persistence, acting as a stable signal anchor
    trend = (c / c.shift(252)) - 1
    trend_vol = ret.rolling(252).std() + 1e-6
    structural_signal = trend / trend_vol
    
    # 2. Residual Momentum: Idiosyncratic price pressure
    # Beta-neutralized returns to isolate stock-specific skill
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    residual_mom = residual.rolling(60).mean()
    
    # 3. Composite Signal: Fusion of structural and idiosyncratic components
    # Use a multiplicative combination to prioritize names exhibiting both
    raw_signal = structural_signal * residual_mom
    
    # 4. Temporal Decay: Increased to 60 days to enforce low churn
    # Reduces turnover regularizer penalty by smoothing factor updates
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # Return final cross-sectional rank for B2 book projection
    # Rank ensures robustness for the projection engine
    return RANK(smoothed)