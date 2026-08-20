from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight vs Intraday Alpha Decomposition
    # Capture overnight gap and intraday drift to isolate microstructure pressure
    overnight_gap = (open_p / close.shift(1)) - 1.0
    intraday_drift = (close / open_p) - 1.0
    
    # 2. Volume-Weight Price Momentum
    # Capturing momentum strength with volume conviction; using EMA(20) for agility
    ret = adj_close / adj_close.shift(20) - 1.0
    vw_momentum = EMA(ret * volume, 20) / (EMA(volume, 20) + 1e-9)
    
    # 3. Market Interaction and Volatility Dampening
    # Normalize by lagged market response and idiosyncratic volatility 
    # This helps in isolating security-specific alpha from market noise
    vol_adj = TS_STD(ret, 20) + 1e-9
    alpha_signal = (vw_momentum + 0.5 * overnight_gap - 0.5 * intraday_drift) * mkt_ret.shift(1)
    norm_alpha = alpha_signal / vol_adj
    
    # 4. Smoothing and Persistence
    # Using EMA(20) to balance signal responsiveness with noise reduction
    # This reduces signal lag compared to 60-day DECAYLINEAR variants
    smoothed_alpha = EMA(norm_alpha, 20)

    # 5. Final Ranking for distributional stability
    # RANK ensures the beta-neutral book projection is well-behaved across time
    return RANK(smoothed_alpha)