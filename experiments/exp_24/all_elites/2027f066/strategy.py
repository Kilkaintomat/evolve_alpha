from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, REGBETA, DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Trend: Non-linear sign-dependent USDRUB tilt
    # Using a 60-day trend normalized by volatility, then applying sign to capture regime shifts
    trend_val = (usdrub - usdrub.shift(60)) / (usdrub.rolling(60).std() + 1e-9)
    macro_trend = np.sign(trend_val) * (trend_val ** 2)

    # 2. Capture Microstructure Pressure: Gap plus VWAP deviation
    # VWAP deviation and overnight gap represent short-term price discovery
    pressure = (vwap / (c + 1e-9)) - 1.0
    gap = (c / (SHIFT(o, 1) + 1e-9)) - 1.0
    raw_signal = (pressure + 0.5 * gap) * (1.0 + 0.1 * macro_trend)

    # 3. Beta Neutralization: Adaptive beta estimation (60 days)
    # Using 60 days instead of 252 to better neutralize recent systemic market noise
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)

    # 4. Liquidity/Volume Scaling: Rank-based turnover normalization
    # Ranking prevents outlier blow-ups in volume/turnover liquidity metrics
    vol_norm = RANK(v / (TS_MEAN(v, 20) + 1e-9))
    liquidity_filter = 1.0 / (turnover.rolling(20).mean() + 1e-9)
    norm_signal = alpha_signal * liquidity_filter * vol_norm

    # 5. Adaptive Smoothing: DecayLinear + Rank
    # DecayLinear preserves signal persistence while reducing autocorrelation drift
    smoothed = DECAYLINEAR(norm_signal, 20)
    
    # Returning rank to ensure cross-sectional stability
    return RANK(smoothed)