from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR reduces turnover and stabilizes signal
    # Volume conviction weighting refines the trend signal
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Advanced Volatility Gate: Parkinson range with non-linear scaling
    # penalizes extreme volatility regimes more aggressively than linear ranks
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Liquidity-Regime Filtered Microstructure
    # Scale reversion component by 60d turnover to differentiate high/low liquidity
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    liq_regime = RANK(turnover.rolling(60).mean())
    micro_signal = -1.0 * micro_reversion * liq_regime

    # 4. Signal synthesis with ZSCORE normalization for balanced blending
    # Prevents one component from dominating due to raw scale differences
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(micro_signal)) * vol_gate

    # 5. Final RANK output for beta-neutral book stability
    return RANK(raw_signal)