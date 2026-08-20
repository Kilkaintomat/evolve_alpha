from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Liquidity-Aware Momentum: Synchronized 120d conviction window
    # Amihud (ret/value) filters noise spikes to improve signal quality
    amihud = (ret.abs() / (value + 1e-6)).rolling(120).mean()
    vol_conviction = vol / (TS_MEAN(vol, 120) + 1e-9) * (1.0 / (1.0 + RANK(amihud)))
    trend = DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Volatility Dampener: Parkinson range to capture intraday noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson)

    # 3. Liquidity-Conditioned Microstructure Filter:
    # Weighting reversion signal by relative turnover to capture liquidity-driven reversals
    rel_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    micro_reversion = (close / (vwap + 1e-9) - 1.0) * rel_turnover
    
    # 4. Signal Synthesis: Combining momentum and conditioned reversion
    # ZSCORE normalization maintains cross-sectional stability for beta-neutral execution
    raw_signal = (0.7 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # 5. Output: Final ranking for execution stability
    return RANK(raw_signal)