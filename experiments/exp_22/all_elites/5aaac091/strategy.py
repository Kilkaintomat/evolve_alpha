from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price data for microstructure calculations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Corwin-Schultz spread proxy to measure microstructure friction
    # Using log-ratios of high and low to capture volatility-based spread
    h_lo = (np.log(h / lo))**2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
    spread_proxy = EMA(h_lo, 2) + EMA(h_lo_2, 2)
    
    # Multi-scale price channel position to reduce lookback rigidity
    # Averaging signals across 5, 12, and 21 days creates a smoother, multi-regime trend proxy
    pos_5 = (c - TS_MIN(lo, 5)) / (TS_MAX(h, 5) - TS_MIN(lo, 5) + 1e-12)
    pos_12 = (c - TS_MIN(lo, 12)) / (TS_MAX(h, 12) - TS_MIN(lo, 12) + 1e-12)
    pos_21 = (c - TS_MIN(lo, 21)) / (TS_MAX(h, 21) - TS_MIN(lo, 21) + 1e-12)
    pos = (pos_5 + pos_12 + pos_21) / 3.0
    
    # Interaction of liquidity friction and trend position
    # We use rank-correlation to capture the cross-sectional relationship
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(spread_proxy), 10)
    
    # Volatility normalization for tail-risk management
    # Dividing by 60-day standard deviation of returns to normalize signal by regime risk
    vol_norm = TS_STD(c.pct_change(1), 60)
    scaled_signal = raw_signal / (vol_norm + 1e-9)
    
    # EMA decay window set to 30 to reduce signal turnover/churn
    # Balancing signal decay with turnover regularizer requirements
    final_factor = EMA(scaled_signal, 30)
    
    return final_factor