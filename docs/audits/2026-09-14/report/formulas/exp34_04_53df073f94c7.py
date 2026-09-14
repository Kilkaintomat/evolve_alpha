from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, TS_STD, REGBETA, RANK, SIGNEDPOWER, DELTA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 60-bar stochastic window for local dynamics as per insights
    denom = TS_MAX(h, 60) - TS_MIN(lo, 60) + 1e-12
    stoch = (c - TS_MIN(lo, 60)) / denom
    
    # Volume normalization for conviction filtering
    v_norm = RANK(v / (TS_MEAN(v, 60) + 1e-12))
    
    # Momentum capture using a longer window to improve decay profile
    mom = RANK(DELTA(c, 10))
    
    # Combination with non-linear processing to prioritize stronger trends
    combined = SIGNEDPOWER((stoch * v_norm) + (0.8 * mom), 1.1)
    
    # Volatility normalization to stabilize signal range
    vol_scaler = SIGNEDPOWER(1.0 / (TS_STD(ret, 60) + 1e-12), 0.5)
    scaled_signal = combined * vol_scaler
    
    # Consolidated 90-bar beta neutralization to reduce noise and overfitting
    beta = REGBETA(scaled_signal, mkt, 90)
    resid = scaled_signal - (beta.shift(1) * mkt)
    
    # EMA smoothing on residual to reduce factor churn and improve information horizon
    smoothed_resid = EMA(resid, 5)
    
    # Final cross-sectional ranking for stable portfolio positioning
    return RANK(smoothed_resid)