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

    # 1. Trend Momentum: 250-day DECAYLINEAR to improve persistence and reduce churn
    # Smoothing the volume conviction with an EMA to reduce noise
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(ret * vol_conviction, 250)

    # 2. Volume-Weighted Overnight Gap: Capture information diffusion
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 3. Volatility Dampener: Parkinson range squared with a cross-sectional rank filter
    # Rank gate excludes extreme volatility regimes to improve MDD
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine using normalized cross-sectional weights
    # Weights adjusted to favor stable trend (0.7), reversion (-0.15), and gap (0.15)
    raw_signal = (0.7 * ZSCORE(trend) - 0.15 * ZSCORE(micro_reversion) + 0.15 * ZSCORE(gap_signal)) * vol_gate

    # Final ranking output applied to stabilize beta-neutral execution book
    # Using EMA to further smooth the final rank output for stability
    return RANK(EMA(raw_signal, 5))