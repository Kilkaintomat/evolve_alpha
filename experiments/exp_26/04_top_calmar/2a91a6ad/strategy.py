from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Trend Momentum: 60-day DECAYLINEAR to ensure persistent, low-churn signal
    # Captured via return persistence against trading volume to filter for conviction
    trend = DECAYLINEAR(ret * (vol / TS_MEAN(vol, 60)), 60)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    # High volatility suggests low-quality trends, used to rescale the momentum signal
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Adds a mean-reverting microstructure component to hedge against momentum extremes
    vwap = panel['vwap'].unstack('secid')
    micro_reversion = (panel['close'].unstack('secid') / vwap) - 1.0

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Multiplicative structure ensures the signal is naturally dampened in high-vol regimes
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution for the harness
    return RANK(raw_signal)