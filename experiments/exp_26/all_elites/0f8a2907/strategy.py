from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Adaptive Trend: Vol-weighted decay to improve signal persistence
    # Using 60-day EMA of volume for conviction minimizes churn vs 252-day
    vol_conv = EMA(vol, 60) / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 120)

    # 2. Overnight Gap: Sentiment capture via open-to-close behavior
    gap = (open_p / close_prev - 1.0) - (close / open_p - 1.0)

    # 3. Microstructure: Close-to-VWAP reversion
    # Weight reduced significantly to prioritize trend and minimize churn
    micro_reversion = -1.0 * (close / (vwap + 1e-9) - 1.0)

    # 4. Volatility Gate: Parkinson non-linear dampener
    # Higher exponent (0.8) for more aggressive risk-off during volatility spikes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson).pow(0.8))

    # 5. Macro Gate: Dampen signal when FX volatility is high
    usd_std = (usdrub / usdrub.shift(60) - 1.0).abs().rolling(60).std()
    macro_gate = 1.0 - RANK(usd_std)

    # 6. Synthesis: Combine components with optimized weights
    # Trend (0.6) dominant, Reversion (0.1) minimized to lower turnover
    raw_signal = (0.6 * ZSCORE(trend) + 0.3 * ZSCORE(gap) + 0.1 * ZSCORE(micro_reversion)) * vol_gate * macro_gate

    # 7. Final ranking for beta-neutral alignment
    return RANK(raw_signal)