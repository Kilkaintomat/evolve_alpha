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

    # 1. Trend Momentum: Increased decay to 252 days to ensure persistent, conviction-weighted signals
    # Using volume-weighted return persistence to filter for high-conviction trends
    vol_norm = vol / TS_MEAN(vol, 60)
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    # High volatility suggests low-quality trends, used to rescale the momentum signal
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Scaled by 60-bar turnover ratio to ensure reversion is liquidity-regime specific
    turnover_ratio = turnover / TS_MEAN(turnover, 60)
    micro_reversion = ((close / vwap) - 1.0) * turnover_ratio

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Multiplicative structure ensures the signal is naturally dampened in high-vol regimes
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution for the harness
    return RANK(raw_signal)