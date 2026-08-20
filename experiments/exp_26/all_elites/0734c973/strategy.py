from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: Increased decay window to 180 bars to enforce persistence and reduce churn
    # Using volume relative to its 60-day average to weight conviction
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 180)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    # Using a non-linear power gate to aggressivly suppress high-volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Hedge against momentum exhaustion
    micro_reversion = (close / vwap) - 1.0

    # 4. Liquidity Filter: Only trade in periods of relative volume excess
    # Prevents trading in illiquid, noisy regimes
    liq_filter = (turnover / (TS_MEAN(turnover, 60) + 1e-9)).clip(0, 2)

    # 5. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Normalization via ZSCORE ensures balanced blending
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate * liq_filter

    # 6. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution for the harness
    return RANK(raw_signal)