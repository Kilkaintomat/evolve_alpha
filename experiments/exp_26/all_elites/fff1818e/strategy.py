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
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to improve persistence and reduce signal noise
    # Smoothed volume conviction filter ensures we maintain quality exposure
    vol_conviction = EMA(vol, 60) / (TS_MEAN(vol, 120) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Volatility and Liquidity Dampener
    # Parkinson range combined with liquidity ratio to penalize high-vol and illiquid regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    liq_ratio = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    # Non-linear gate: penalize high vol and low-liquidity (illiquidity as inverse of liq_ratio)
    vol_liq_gate = 1.0 / (1.0 + RANK(parkinson) + (1.0 / (liq_ratio + 1e-9)))

    # 3. Microstructure Filter: Close-to-VWAP divergence proxy
    # Mean-reverting micro-signal hedges against momentum exhaustion extremes
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # ZSCORE ensures robust cross-sectional balancing before scaling
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion)) * vol_liq_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # Ensures a neutral cross-sectional distribution, essential for the harness
    return RANK(raw_signal)