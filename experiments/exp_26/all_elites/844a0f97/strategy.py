from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Volume-Weighted Dual-Horizon Momentum
    # Combining fast and slow trends provides stability and regime adaptability
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = 0.4 * DECAYLINEAR(ret * vol_conviction, 60) + 0.6 * DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Microstructure Pressure: VWAP-divergence
    # Normalized by Parkinson range to adjust for intraday volatility noise
    log_range = np.log(high / (low + 1e-9))
    parkinson_5d = EMA(log_range**2, 5).pow(0.5)
    parkinson_60d = EMA(log_range**2, 60).pow(0.5)
    pressure = -(close - vwap) / (close * (parkinson_5d + 1e-9))

    # 3. Volatility Term-Structure Gate
    # Captures regime-specific volatility spikes to improve tail consistency
    # Ratio of short-term to long-term vol helps identify unstable microstructure
    vol_ratio = (parkinson_5d + 1e-9) / (parkinson_60d + 1e-9)
    regime_gate = 1.0 / (1.0 + RANK(vol_ratio).pow(0.5))

    # 4. Signal Synthesis: Balanced combination to minimize style drift
    # Incorporate the regime gate to suppress signal during unstable periods
    # ZSCORE normalization ensures components are comparable cross-sectionally
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(pressure)) * regime_gate

    # 5. Final Smoothing and Ranking
    # EMA smoothing reduces churn and optimizes for turnover regularizer
    return RANK(EMA(raw_signal, 5))