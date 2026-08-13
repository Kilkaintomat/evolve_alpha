from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Institutional Flow: Return-Volume correlation captures participation bias
    # Using 30-day window to identify institutional persistence
    flow = CORR(ret, vol, 30)

    # 2. Parkinson Volatility: Robust microstructure noise measurement
    # Scaling the signal by vol prevents high-vol outliers from dominating the B2 book
    parkinson_vol = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(30).mean().pow(0.5) + 1e-6

    # 3. Abnormal Volume: Identify liquidity-driven anomalies
    # Cross-sectional rank ensures we catch relative volume spikes
    vol_ma = TS_MEAN(vol, 40)
    abnormal_vol = RANK(vol / (vol_ma + 1e-9))

    # 4. Composite signal generation
    # Interaction of flow, liquidity and volatility normalization
    raw_signal = (flow * abnormal_vol) / vol_adj

    # 5. Temporal Decay: Extended to 90 bars to optimize turnover
    # Reduces high-churn components and suppresses noise
    smoothed = DECAYLINEAR(raw_signal, 90)

    # 6. Final cross-sectional ranking provides a stable input for the B2 book
    # Normalizing with ZSCORE(RANK) ensures the factor is standard normal
    return ZSCORE(RANK(smoothed))