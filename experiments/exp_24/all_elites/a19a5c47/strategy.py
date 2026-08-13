from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Macro-condition: Determine macro trend to tilt signal
    # Use USDRUB change sign to identify risk-off/on pressure
    fx_trend = np.sign(fx - fx.shift(10))

    # 2. Volatility Normalization: Rank-based Parkinson volatility
    # Rank-normalization suppresses extreme spikes that plague raw vol
    parkinson = ((h - l) / (c + 1e-9))**2
    vol_norm = RANK(parkinson.rolling(20).mean())

    # 3. Non-linear Signal: Sign-interaction of mean reversion and trend
    # Capture cross-sectional anomaly as interaction of returns and macro factor
    raw_signal = -1.0 * RANK(ret.rolling(20).mean()) * fx_trend
    filtered_signal = raw_signal / (vol_norm + 0.1)

    # 4. Idiosyncratic Residual Alpha
    # Neutralize beta to reduce market correlation and focus on stock-specific skill
    beta = REGBETA(filtered_signal, mkt, 60)
    res_alpha = filtered_signal - (beta.shift(1) * mkt)

    # 5. Persistence Smoothing: Strong EMA decay
    # Heavy smoothing reduces turnover, addressing high regularizer costs
    smoothed = EMA(RANK(res_alpha), 30)

    # Final cross-sectional rank for stable long-only construction
    return RANK(smoothed)