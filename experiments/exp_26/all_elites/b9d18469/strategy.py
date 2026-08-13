from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core market primitives
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Improved Trend: Hybrid momentum with 60-day decay to reduce churn
    # Using volume-conviction weighted returns to improve trend quality
    vol_conv = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 10)
    trend = DECAYLINEAR(ret * vol_conv, 60)

    # 2. Liquidity Risk Mechanism: Amihud-based liquidity shock
    # Measures sensitivity to funding shocks which often precedes liquidity-driven sell-offs
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = amihud / (TS_MEAN(amihud, 60) + 1e-9)
    liq_factor = -RANK(liq_shock)

    # 3. Volatility Gate: Parkinson range-based dampener
    # Using a 20-day window to remain responsive to rapid regime shifts
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.5))

    # 4. Signal Synthesis: Combine trend and liquidity risk
    # Reducing weight on raw reversal to prioritize structural trend and risk factors
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(liq_factor)) * vol_gate

    # 5. Final Smoothing: 40-day EMA to ensure signal persistence and low churn
    # Consistent with low-churn requirements to manage turnover regularizer
    return RANK(EMA(raw_signal, 40))