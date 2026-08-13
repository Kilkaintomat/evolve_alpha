from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for wide format operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Macro-condition: Determine macro trend to tilt signal
    # Use USDRUB change to identify risk pressure
    fx_trend = np.sign(fx - fx.shift(10))

    # 2. Volatility Normalization: Rank-based Parkinson volatility
    # Suppress extreme spikes to ensure cross-sectional stability
    parkinson = ((h - l) / (c + 1e-9))**2
    vol_norm = RANK(parkinson.rolling(20).mean())

    # 3. Non-linear Signal: Mean reversion interaction with macro factor
    # Captures cross-sectional anomalies conditioned by USD/RUB trend
    raw_signal = -1.0 * RANK(ret.rolling(20).mean()) * fx_trend
    filtered_signal = raw_signal / (vol_norm + 0.1)

    # 4. Multi-horizon Residual Alpha
    # Blend of 10, 20, and 60-day beta windows captures short, medium, and long term market linkages
    b10 = REGBETA(filtered_signal, mkt, 10)
    b20 = REGBETA(filtered_signal, mkt, 20)
    b60 = REGBETA(filtered_signal, mkt, 60)
    beta_blend = 0.2 * b10 + 0.3 * b20 + 0.5 * b60
    res_alpha = filtered_signal - (beta_blend.shift(1) * mkt)

    # 5. Persistence Smoothing: Strong EMA decay
    # Increased window to 90 reduces signal churn and regularizer costs while keeping core signal logic
    smoothed = EMA(RANK(res_alpha), 90)

    # Final cross-sectional rank for stable long-only construction
    return RANK(smoothed)