from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_SUM, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Overnight gap component
    # Capture information embedded in the overnight price move
    # Use inverse rolling volatility to downweight noisy/volatile gaps
    gap = (o / prev_c) - 1
    vol_20 = ret.rolling(20).std()
    gap_signal = gap / (vol_20 + 1e-9)

    # 2. Liquidity: Stabilized Amihud
    # Use log-rank transform to stabilize the denominator for cross-sectional ranking
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    amihud_stabilized = RANK(np.log1p(amihud + 1e-9))

    # 3. Institutional Flow: Adaptive Multi-scale drift
    # Capture volume-weighted price drift across multiple lookbacks
    vol_ma_60 = TS_MEAN(vol, 60)
    vol_weight = vol / (vol_ma_60 + 1e-9)
    short_drift = TS_SUM(ret * vol_weight, 5)
    long_drift = TS_SUM(ret * vol_weight, 40)
    drift_signal = short_drift + 0.7 * long_drift

    # 4. Composite construction
    # Combine gap alpha with drift alpha, moderated by liquidity
    raw_signal = (gap_signal + drift_signal) / (amihud_stabilized + 1e-9)

    # 5. Temporal Decay
    # Reduce decay window to improve responsiveness to regime shifts
    smoothed = DECAYLINEAR(raw_signal, 45)

    # Final cross-sectional rank for beta-neutral projection
    return RANK(smoothed)