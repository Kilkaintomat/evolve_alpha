from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson range volatility: log(h/l)^2 normalized over 60 days
    # Parkinson provides a more robust estimate of true daily vol than close-to-close returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # Liquidity friction proxy: Amihud-like magnitude (abs(ret)/turnover)
    # ZSCORE forces cross-sectional stability by removing magnitude bias
    amihud_proxy = ZSCORE(EMA(abs(ret) / (v + 1e-9), 60))

    # Trend persistence signal: decay-weighted trend to capture momentum without high churn
    # Replaces the noisy volume spike signal to reduce factor_autocorr_raw and turnover_reg
    short_trend = EMA(c, 20)
    trend_signal = ZSCORE(DECAYLINEAR(short_trend, 60))

    # Combine: Liquidity friction (risk) vs Trend (reward)
    # Normalization prevents extreme volatility bias during market stress
    raw_signal = trend_signal / (ZSCORE(vol_smooth) + 1e-9) - amihud_proxy

    # Use RANK to ensure cross-sectional robustness and limit outlier impact
    # This produces a stable ranking compatible with the long-only harness
    return RANK(raw_signal)