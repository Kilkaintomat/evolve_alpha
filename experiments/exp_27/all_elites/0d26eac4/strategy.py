from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow Proxy: Return-Volume correlation
    # Captures participation bias at the daily frequency
    flow = CORR(ret, vol, 30)

    # 2. Overnight Gap: Information from open-to-close jumps
    # Used to identify mean-reversion potential across the gap
    overnight_gap = (open_p / close.shift(1) - 1)

    # 3. Parkinson Volatility: Robust microstructure noise measurement
    # Parkinson range is less sensitive to intraday noise than close-close vol
    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6

    # 4. Abnormal Volume: Identify liquidity-driven anomalies
    # Normalizing volume by a 40-day moving average highlights intensity surges
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 5. Composite signal construction
    # Interaction of flow, gap, and liquidity intensity, scaled by volatility
    raw_signal = (flow + overnight_gap) * abnormal_vol / vol_adj

    # 6. Temporal Decay: Extended to 90 bars
    # Longer decay window reduces churn and enhances signal persistence
    smoothed = DECAYLINEAR(raw_signal, 90)

    # Final cross-sectional ranking provides a stable input
    # ZSCORE/RANK ensures Gaussian-like output distribution for B2 book projection
    return ZSCORE(RANK(smoothed))