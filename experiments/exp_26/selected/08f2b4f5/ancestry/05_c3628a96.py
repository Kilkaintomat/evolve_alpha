from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR for signal persistence
    # Volume-weighted to prioritize high-conviction institutional moves
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 120)

    # 2. Regime-Aware Volatility Gate: Parkinson range dampener
    # 120-day window to capture broader volatility regimes rather than short-term noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(120).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Structural Reversion: Close-to-VWAP divergence
    # Captures mean-reversion around the institutional execution average
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Combine trend with mean-reversion and apply vol-gating
    # RANK ensures robustness against cross-sectional outliers
    raw_signal = (RANK(trend) - (0.5 * RANK(micro_reversion))) * vol_gate

    # Return final ranked output for beta-neutral execution
    return RANK(raw_signal)