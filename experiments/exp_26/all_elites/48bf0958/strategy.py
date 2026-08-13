from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 60-day DECAYLINEAR window aligns better with shorter IC decay observed in the market
    # Smoothing the volume conviction with a 5-day EMA to reduce short-term noise
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(ret * vol_conviction, 60)

    # 2. Volume-Weighted Overnight Gap: Information diffusion metric
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 3. Volatility Gate: Parkinson range squared to penalize noisy regime assets
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 4. Microstructure: Close-to-VWAP divergence captures intraday liquidity pressure
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine normalized components
    # Weights favor stable trend (0.6), micro-reversion (-0.2), and gap (0.2)
    raw_signal = (0.6 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(gap_signal)) * vol_gate

    # 6. Persistence Filtering: Applying 20-day EMA to reduce signal churn/turnover costs
    # This forces the signal to persist over several days rather than reacting to daily noise
    smoothed_signal = EMA(raw_signal, 20)

    # Final ranking output to stabilize beta-neutral execution book
    return RANK(smoothed_signal)