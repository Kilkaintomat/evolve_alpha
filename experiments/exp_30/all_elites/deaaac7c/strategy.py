from __future__ import annotations
import pandas as pd
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns into (begin, secid) wide frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # Component 1: Overnight Gap (Open - Prev Close)
    # Captures overnight sentiment; normalized by 20-bar volatility to ensure scale invariance
    gap = o - prev_c
    gap_z = ZSCORE(gap.rolling(20).std())

    # Component 2: Intraday Range (High - Low)
    # Captures intraday volatility/pressure, which often contains mean-reversion info
    range_val = h - l
    range_z = ZSCORE(range_val.rolling(20).mean())

    # Component 3: Relative Strength (Close vs Open)
    # Captures intraday trend momentum
    intraday_ret = (c - o) / o
    intraday_z = ZSCORE(intraday_ret.rolling(20).mean())

    # Combine components with exponential smoothing to reduce signal noise and turnover
    # We subtract intraday_z as a reversal mechanism since pure momentum is often crowded
    signal = gap_z + range_z - intraday_z
    
    # Apply EMA to smooth the final signal and lower turnover/churn
    return EMA(signal, 5)