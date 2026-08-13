from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Hybrid Trend Momentum: Combine 60-day and 252-day trends for stability
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 10)
    trend = 0.3 * DECAYLINEAR(ret * vol_conviction, 60) + 0.7 * DECAYLINEAR(ret * vol_conviction, 252)

    # 2. Mean-Reversion Component: Distance to 252-day high
    # Penalizes assets that have already surged, adding a structural mean-reverting bias
    dist_to_high = (close / TS_MAX(close, 252)) - 1.0
    
    # 3. Microstructure: Amihud-weighted reversion
    amihud = ret.abs() / (value + 1e-9)
    micro_reversion = ((close / (vwap + 1e-9)) - 1.0) * (1.0 - RANK(amihud))

    # 4. Parkinson Volatility Gate: Shortened to 20-day for regime responsiveness
    parkinson = (np.log(high) - np.log(low)).pow(2)
    parkinson_decay = EMA(parkinson, 20).pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_decay).pow(0.5))

    # 5. Signal Synthesis: Combined with distance-to-high factor
    # Adding mean reversion to balance trend momentum
    raw_signal = (0.5 * ZSCORE(trend) - 0.3 * ZSCORE(micro_reversion) - 0.2 * ZSCORE(dist_to_high)) * vol_gate

    # Final ranking with EMA(10) smoothing to reduce execution churn and costs
    return RANK(EMA(raw_signal, 10))