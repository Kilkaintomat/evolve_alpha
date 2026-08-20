from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for momentum calculations to account for corporate actions
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Residual Momentum (120-day window)
    # Reduces sensitivity to short-term noise and market beta
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(120).mean()

    # 2. Volume-weighted Liquidity Pressure
    # Normalize volume to identify abnormal trading activity that validates price moves
    vol_norm = vol / TS_MEAN(vol, 60)
    signal_raw = momentum * vol_norm

    # 3. Smoothing to reduce turnover
    # 150-day DECAYLINEAR window ensures low rank autocorrelation
    smoothed = DECAYLINEAR(signal_raw, 150)

    # 4. Final cross-sectional normalization
    # ZSCORE ensures the factor is neutral across the cross-section
    return ZSCORE(smoothed)