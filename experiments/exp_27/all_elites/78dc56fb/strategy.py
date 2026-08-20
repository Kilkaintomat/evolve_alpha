from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Flow: Return-Volume correlation (30d) captures participation bias
    flow = CORR(ret, vol, 30)

    # 2. Overnight Gap vs Intraday Return: Microstructure anomaly
    # Overnight component targets gap mean-reversion
    overnight_gap = (open_p / close.shift(1) - 1)
    intraday_ret = (close / open_p - 1)
    gap_anomaly = overnight_gap - intraday_ret

    # 3. Parkinson Volatility: Robust microstructure noise measurement
    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6

    # 4. Abnormal Volume: Identify liquidity-driven intensity
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = vol / (vol_ma + 1e-9)

    # 5. Composite signal: ZSCORE normalization for balanced summation
    # Normalizing each component prevents one scale from dominating
    raw_signal = ZSCORE(flow) + ZSCORE(gap_anomaly) + ZSCORE(abnormal_vol)
    scaled_signal = raw_signal / vol_adj

    # 6. Temporal Decay: 30-bar window for better responsiveness
    # Shorter window reduces autocorrelation and improves ICIR
    smoothed = DECAYLINEAR(scaled_signal, 30)

    # Return final cross-sectional rank for B2 book projection
    return RANK(smoothed)