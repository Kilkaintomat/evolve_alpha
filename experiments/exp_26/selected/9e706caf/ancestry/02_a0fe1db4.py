from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_SUM, SHIFT, EMA, ZSCORE, TS_CORR, REGBETA
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core datasets for wide vectorized operations
    v = panel['volume'].unstack('secid')
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # 1. Volume RSI Component (short-term conviction proxy)
    # Captures imbalance in trading volume intensity over 20 bars
    dv = v - SHIFT(v, 1)
    vol_rsi = (TS_SUM(GREATER(dv, 0.0), 20) - TS_SUM(GREATER(-dv, 0.0), 20)) / (TS_SUM(dv.abs(), 20) + 1e-12)
    
    # 2. Price-Volume Trend (long-term microstructure conviction)
    # Measures alignment between price performance and trading activity
    pv_corr = TS_CORR(ret, v, 60)
    
    # 3. Macro-Beta Residualization (structural anchor)
    # Removes Brent-beta sensitivity to focus on idiosyncratic market-agnostic skill
    beta_brent = REGBETA(ret, brent.pct_change(1), 60)
    residual_alpha = (vol_rsi + pv_corr) - (beta_brent.shift(1) * brent.pct_change(1))
    
    # 4. Smoothing to enforce lower turnover and higher rank autocorrelation
    # EMA 60 stabilizes the signal significantly, reducing the turnover regularizer
    smoothed_alpha = EMA(residual_alpha, 60)
    
    # 5. Cross-sectional normalization for portfolio consistency
    return ZSCORE(smoothed_alpha)