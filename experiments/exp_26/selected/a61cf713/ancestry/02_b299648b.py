from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close_prev = close.shift(1)

    # 1. Improved Trend Momentum: Use 120-day DECAYLINEAR for higher persistence and lower turnover
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Price-Volume Interplay: Correlation between return and volume adds non-linear micro-structure alpha
    pv_interplay = TS_CORR(ret, vol, 20)

    # 3. Microstructure Filter: Close-to-VWAP divergence (reduced weight to prevent churn)
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 4. Volatility Gate: Parkinson range to penalize regime-driven noise
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 5. Signal Synthesis: Combine components with adjusted weights to balance momentum and stability
    # Reduced micro_reversion weight (from 0.4 to 0.2) to mitigate turnover impact
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(pv_interplay) - 0.2 * ZSCORE(micro_reversion)) * vol_gate

    # 6. Return RANK to maintain a stable cross-sectional distribution for the beta-neutral book
    return RANK(raw_signal)