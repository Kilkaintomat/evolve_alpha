from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 60d decay window for institutional persistence
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 60)

    # 2. Non-linear Liquidity Gate: Capture unexpected liquidity changes
    # Amihud shock normalized and transformed by SIGNEDPOWER
    amihud = ret.abs() / (turnover + 1e-9)
    amihud_shock = SIGNEDPOWER(amihud / (TS_MEAN(amihud, 60) + 1e-9), 1.5)
    liquidity_gate = 1.0 - RANK(amihud_shock)

    # 3. Signal Synthesis: Focused hierarchy
    # Applying equal weight to robust trend and structural liquidity components
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(liquidity_gate))

    # 4. Smoothing: 10-day EMA strikes balance between turnover and recency
    # Reduces lag compared to 20d EMA while keeping churn under control
    smoothed = EMA(raw_signal, 10)

    # Output rank ensures cross-sectional, beta-neutral alignment
    return RANK(smoothed)