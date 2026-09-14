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
    
    # 20-bar stochastic window for responsiveness to recent regime shifts
    denom = TS_MAX(h, 20) - TS_MIN(lo, 20) + 1e-12
    stoch = (c - TS_MIN(lo, 20)) / denom
    
    # Volume normalization for conviction filtering
    v_norm = RANK(v / (TS_MEAN(v, 60) + 1e-12))
    
    # Momentum capture using a 10-bar lookback for execution alignment
    mom = RANK(DELTA(c, 10))
    
    # Hourly reversal mechanism to capture intraday mean reversion
    reversal = -RANK(DELTA(c, 1))
    
    # Combination with non-linear processing to prioritize stronger trends and short-term mean reversion
    combined = SIGNEDPOWER((stoch * v_norm) + (0.8 * mom) + (0.5 * reversal), 1.2)
    
    # Volatility normalization to stabilize signal range
    vol_scaler = SIGNEDPOWER(1.0 / (TS_STD(ret, 20) + 1e-12), 0.5)
    scaled_signal = combined * vol_scaler
    
    # Adjusted 45-bar beta neutralization for faster adaptation to market regime
    beta = REGBETA(scaled_signal, mkt, 45)
    resid = scaled_signal - (beta.shift(1) * mkt)
    
    # Light EMA smoothing on residual to reduce factor churn
    smoothed_resid = EMA(resid, 2)
    
    # Final cross-sectional ranking for stable portfolio positioning
    return RANK(smoothed_resid)