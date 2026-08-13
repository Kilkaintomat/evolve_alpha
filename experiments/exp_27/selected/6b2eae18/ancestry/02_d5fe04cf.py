from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close_prev = close.shift(1)
    
    # 1. Microstructure component: Sentiment and Persistence
    # Capture overnight vs. intraday alpha split to differentiate microstructure drivers
    gap = (open_p / close_prev) - 1
    intraday = (close / open_p) - 1
    
    # 2. Stability normalization: 20-day market trend for regime conditioning
    # Use a longer trend to avoid noise-driven regime flipping
    regime_trend = mkt_ret.rolling(20).mean()
    
    # 3. Composite Signal Construction
    # Combine gap and intraday momentum, weighted by market regime intensity
    raw_signal = (gap + intraday) * np.sign(regime_trend)
    
    # 4. Volatility Scaling
    # Use 60-day rolling standard deviation to normalize signal strength across assets
    vol_norm = TS_STD(close.pct_change(), 60)
    norm_signal = raw_signal / (vol_norm + 1e-6)
    
    # 5. Turnover Optimization
    # Increase decay window to 120 bars to reduce signal turnover and improve Martin ratio
    smoothed = DECAYLINEAR(norm_signal, 120)
    
    # FINAL: Robust rank-based signal for beta-neutral projection subspace
    # RANK ensures stability and robustness in long-short book construction
    return RANK(smoothed)