from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: Increased decay window (120d) for persistence
    # Volume-weighted returns track institutional conviction more reliably than raw momentum
    trend = DECAYLINEAR(ret * (vol / (TS_MEAN(vol, 60) + 1e-9)), 120)

    # 2. Volatility Dampener: Non-linear Parkinson range gate
    # Penalizes extreme volatility regimes more aggressively to improve Martin Recency
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + 10.0 * RANK(parkinson))

    # 3. Microstructure Filter: Mean-reverting divergence from VWAP
    # Divergence from daily VWAP provides a contrarian microstructure hedge
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Dynamic normalization via ZSCORE
    # ZSCORE ensures unbiased combination of disparate microstructure and momentum signals
    raw_signal = (ZSCORE(trend) - 0.5 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Global Ranking: Output cross-sectional rank for beta-neutral book stability
    # Ranking the signal maps volatility-dampened alpha into a uniform distribution
    return RANK(raw_signal)