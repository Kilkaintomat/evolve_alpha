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

    # 1. Trend Momentum: 120-day DECAYLINEAR to ensure more persistence and lower churn
    # Captured via return persistence against trading volume to filter for conviction
    # Using longer horizon (120 vs 60) to reduce signal turnover.
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 120)

    # 2. Volatility Dampener: Non-linear Parkinson range to capture intraday noise
    # Squaring the rank to aggressively penalize high-volatility regimes.
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Adds a mean-reverting microstructure component to hedge against momentum extremes
    vwap = panel['vwap'].unstack('secid')
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # ZSCORE ensures components are normalized before the non-linear gate
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution, preserving the alpha signal
    return RANK(raw_signal)