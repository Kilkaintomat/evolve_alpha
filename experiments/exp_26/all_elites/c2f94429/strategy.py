from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume primitives, unstacked for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Smoothed Conviction-Weighted Trend: Uses decay-weighted volume as baseline
    # Extended decay (90) to reduce signal churn and increase durability
    vol_baseline = DECAYLINEAR(vol, 60)
    vol_ratio = vol / (vol_baseline + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 90)

    # 2. Non-linear Volatility Gate: Parkinson range to capture intraday noise
    # Elevated the rank to power 2 to dampen high-noise/low-quality signals more aggressively
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Microstructure Reversion: Close-to-VWAP divergence proxy
    # Provides mean-reversion contrast to the trend-momentum component
    micro_reversion = (panel['close'].unstack('secid') / vwap) - 1.0

    # 4. Signal Synthesis: Dynamic normalization via ZSCORE before integration
    # Weights selected to emphasize trend signal stability while gating for regime quality
    raw_signal = (0.75 * ZSCORE(trend) - 0.25 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Final RANK transformation: Produces a stationary distribution for B2 projection
    # This normalization ensures cross-sectional consistency across all bars
    return RANK(raw_signal)