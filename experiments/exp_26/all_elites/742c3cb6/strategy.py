from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Trend Momentum: 120-day DECAYLINEAR to increase signal persistence
    # Extended window reduces turnover compared to 60-day baseline
    vol_ratio = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_ratio, 120)

    # 2. Volatility Gate: Non-linear Parkinson dampener
    # Squaring the rank increases sensitivity to extreme volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(2))

    # 3. Microstructure Filter: Close-to-VWAP reversion
    # Mean-reverting component provides a structural check for momentum extremes
    micro_reversion = (close / vwap) - 1.0

    # 4. Signal Synthesis: Combine using normalized cross-sectional weights
    # Z-scoring ensures components are comparable before blending
    raw_signal = (RANK(trend) - (0.4 * RANK(micro_reversion))) * vol_gate

    # Return final ranked output for beta-neutral execution
    return RANK(raw_signal)