from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to improve persistence and reduce churn
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conviction, 120)

    # 2. Volume-Weighted Overnight Gap: Capture information diffusion on high conviction
    # Using volume ratio as a proxy for overnight liquidity relative to daily norm
    overnight_gap = (open_p / close_prev) - 1.0
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    gap_signal = overnight_gap * vol_ratio

    # 3. Volatility Dampener: Parkinson range squared to sharpen risk penalty
    # Squaring the gate makes it more aggressive against high-vol names
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence proxy
    # Reduced the reversion weight to 0.2 to lower turnover
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Signal Synthesis: Combine using normalized cross-sectional weights
    # Trend (0.6), Reversion (-0.2), and Gap (0.2) with vol-gate dampening
    raw_signal = (0.6 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.2 * ZSCORE(gap_signal)) * vol_gate

    # Final ranking output for beta-neutral execution book stability
    return RANK(raw_signal)