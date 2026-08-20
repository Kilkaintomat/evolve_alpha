from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover_ratio = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to ensure persistent, lower-churn signal
    # Using a smoothed volume baseline to filter for sustained conviction
    vol_smooth = DECAYLINEAR(vol, 60)
    trend = DECAYLINEAR(ret * (vol / (vol_smooth + 1e-9)), 120)

    # 2. Non-linear Volatility Gate: Parkinson range to capture intraday noise
    # Power-gating (power=2) penalizes high volatility extremes more aggressively
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Dynamic Microstructure Filter: Close-to-VWAP divergence scaled by liquidity
    # Liquidity regime (turnover) modulates the strength of the reversion signal
    micro_reversion = (close / vwap) - 1.0
    liq_regime = ZSCORE(turnover_ratio.rolling(60).mean())
    micro_signal = micro_reversion * (1.0 + liq_regime)

    # 4. Signal Synthesis: Combine trend with Microstructure and Vol-gate
    # Multiplicative structure ensures the signal is naturally dampened in high-vol/low-liq regimes
    raw_signal = (0.7 * ZSCORE(trend) - 0.3 * ZSCORE(micro_signal)) * vol_gate

    # 5. Final Ranking for Beta-Neutral book execution
    # RANK ensures a neutral cross-sectional distribution and stabilizes the signal
    return RANK(raw_signal)