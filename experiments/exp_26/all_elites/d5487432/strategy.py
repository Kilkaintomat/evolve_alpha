from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale the entire signal
    # Using a 60-day lookback to capture shift in macro-regime
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Combine 60-day and 120-day trends
    # Balancing stability and recency to improve ICIR recency metrics
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend_fast = DECAYLINEAR(ret * vol_conviction, 60)
    trend_slow = DECAYLINEAR(ret * vol_conviction, 120)
    trend = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Volume-Weighted Overnight Gap: Information diffusion signal
    # Helps separate signal from pure daily trend momentum
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 4. Volatility Dampener: Parkinson range squared with decay-weighting
    # Decay-weighting improves responsiveness to regime changes compared to simple means
    parkinson = (np.log(high) - np.log(low)).pow(2)
    smoothed_parkinson = EMA(parkinson, span=30)
    vol_gate = 1.0 / (1.0 + RANK(smoothed_parkinson.pow(0.5)).pow(2))

    # 5. Microstructure Filter: Close-to-VWAP divergence to capture mean reversion
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combine using macro-conditioned weights
    # Weights optimized for lower turnover and higher consistency
    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # Final ranking with EMA(3) smoothing to improve signal freshness and reduce churn
    return RANK(EMA(raw_signal, 3))