from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Volume-Weighted Dual-Horizon Momentum
    # Combining fast (60d) and slow (180d) trends for better stability/recency
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 180)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 2. Microstructure Pressure: VWAP-divergence
    # Normalizing by Parkinson range to adjust for intraday volatility noise
    parkinson = (np.log(high) - np.log(low)).rolling(20).mean().pow(0.5)
    pressure = -(close - vwap) / (close * (parkinson + 1e-9))

    # 3. Volatility Dampener
    # Using ZSCORE of rolling Parkinson range to penalize high-vol name outliers
    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson.rolling(60).mean()).clip(0, None))

    # 4. Signal Synthesis: Balanced combination to minimize style drift
    # Blending trend and microstructure pressure
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(pressure)) * vol_dampener

    # 5. Final Smoothing and Ranking
    # EMA smoothing reduces churn and optimizes for turnover regularizer
    return RANK(EMA(raw_signal, 5))