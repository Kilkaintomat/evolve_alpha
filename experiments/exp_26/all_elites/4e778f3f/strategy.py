from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Momentum: 40-day trend capture with volume conviction
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal: 5-day reversal for short-term mean reversion
    reversal = -RANK(ret.rolling(5).sum())

    # 3. Microstructure: Intraday gap mean reversion
    # Captured as the difference between open and yesterday close to exploit overnight sentiment decay
    overnight_norm = (open_p / close_prev - 1.0) - (open_p / close_prev - 1.0).rolling(20).mean()
    gap_reversion = -RANK(overnight_norm)

    # 4. Liquidity Interaction: Microstructure-friction reversal
    # Replaces Parkinson gate with Amihud impact-cost sensitivity
    amihud = ret.abs() / (turnover + 1e-9)
    liq_tilt = -RANK(amihud / (TS_MEAN(amihud, 60) + 1e-9))
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 5. Signal Synthesis: Combined components with weight optimization
    # Weighted to prioritize microstructure-liquidity interplay over raw momentum
    raw_signal = (0.3 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.25 * ZSCORE(pressure) + 0.2 * ZSCORE(liq_tilt))

    # 6. Smoothing: 50-day DECAYLINEAR window to optimize turnover and persistence
    # Increased window length to lower signal turnover and stabilize the rank-series
    return RANK(DECAYLINEAR(raw_signal, 50))