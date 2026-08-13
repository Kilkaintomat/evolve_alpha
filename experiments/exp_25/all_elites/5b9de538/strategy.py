from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, LOG, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input data for wide panel processing
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture VWAP deviation relative to Parkinson volatility
    # Parkinson range provides a more stable volatility estimate than high-low raw differences
    parkinson = (h - l) / (c + 1e-9)
    vol_norm_pressure = (c - vwap) / (c * (TS_MEAN(parkinson, 20) + 1e-9))

    # 2. Abnormal Volume Signal: Log-transformed to reduce sensitivity to liquidity traps
    # LOG transformation stabilizes the distribution of volume shocks across varying periods
    avg_vol = TS_MEAN(tv, 20)
    abnormal_vol = LOG(tv / (avg_vol + 1e-9) + 1.0)

    # 3. Combine microstructure and volume signals
    # Multiplication aligns the price pressure with institutional volume conviction
    raw_signal = vol_norm_pressure * abnormal_vol

    # 4. Market Trend Conditioning: Align with 20-day trend
    # Using sign of the mean return to ensure directional consistency
    mkt_trend = np.sign(TS_MEAN(mkt_ret, 20))
    conditioned_signal = raw_signal * mkt_trend

    # 5. Temporal Smoothing: 40-bar decay to balance signal persistence vs churn
    # 40 bars provides sufficient smoothing to avoid unnecessary turnover costs
    smoothed = DECAYLINEAR(conditioned_signal, 40)

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the cross-sectional distribution stable for selection purposes
    return ZSCORE(smoothed)