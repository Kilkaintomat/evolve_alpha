from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = panel['close'].shift(1).unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. VWAP Pressure component: captures intraday liquidity friction
    # Smooth with 5-day mean to focus on multi-day trend exhaustion
    pressure = ((close - vwap) / (close + 1e-9)).rolling(5).mean()

    # 2. Volume Anomaly: Microstructure-based liquidity proxy
    # Using 60-day median provides a stable baseline for abnormal trading
    vol_anomaly = volume / (volume.rolling(60).median() + 1e-9)

    # 3. Overnight Gap Component: Captures overnight information diffusion
    # Normalized by volatility to prevent high-vol names from dominating the gap signal
    gap = (open_p / prev_close) - 1.0
    gap_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()**0.5
    gap_signal = gap / (gap_vol + 1e-9)

    # 4. Composite Signal Construction: Blending intraday, volume, and overnight factors
    raw_signal = (pressure * vol_anomaly) + gap_signal

    # 5. Volatility Scaling (Path Quality Filter):
    # Penalize signal magnitude in high-volatility regimes to ensure alpha comes from trend-consistency
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(30).mean()**0.5
    scaled_signal = raw_signal / (parkinson_vol + 1e-9)

    # 6. Smoothing: 150-day EMA to strictly limit annual turnover and churn penalty
    # Increasing from 60 to 150 to reduce signal_turnover_ann penalty
    smoothed_signal = EMA(scaled_signal, 150)

    # 7. Beta-neutralization: Isolating idiosyncratic performance
    beta = REGBETA(ret, mkt_ret, 250)
    alpha = smoothed_signal - (beta.shift(1) * mkt_ret)

    # 8. Cross-sectional ZSCORE to produce final ranking
    # Ensures portfolio dispersion and valid long-only book formation
    return ZSCORE(alpha)