from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components for vectorized cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Mean Reversion: VWAP divergence
    # Measures the distance from volume-weighted fair value to capture reversion pressure
    vwap_pressure = -(c - vw) / (c + 1e-9)

    # 2. Overnight Gap: Captures news-driven structural drift
    # Using log-gap for better scale consistency
    gap = np.log(o / (c_prev + 1e-9))

    # 3. Trend Conviction: Volume-weighted return trend
    # Uses 40-day window to capture institutional trend persistence
    vw_trend = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 4. Volatility Normalization: 60-day Parkinson range
    # Parkinson range is a more robust volatility measure than simple variance
    log_range = np.log(h / (l + 1e-9))
    vol_norm = (log_range**2).rolling(60).mean().pow(0.5)

    # 5. Composite Alpha Synthesis
    # Combining reversal, momentum, and gap signals, normalized by range volatility
    raw_signal = (vwap_pressure + gap + vw_trend) / (vol_norm + 1e-9)

    # 6. Smoothing and Ranking
    # Reduced EMA window to 20 to prioritize signal recency and reduce signal autocorrelation
    smoothed = EMA(raw_signal, 20)

    # RANK ensures cross-sectional stationarity and limits outlier impact, stabilizing the B2 projection
    return RANK(smoothed)