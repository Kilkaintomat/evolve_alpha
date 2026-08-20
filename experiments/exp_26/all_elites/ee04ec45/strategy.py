from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives for microstructure signals
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Overnight Gap: microstructure information distinct from intraday
    # Normalize gap by trailing volatility to handle different volatility regimes
    gap = (panel['open'].unstack('secid') / c_lag) - 1
    gap_norm = gap / (TS_STD(gap, 20) + 1e-12)

    # 2. Volume-Weighted Reversal (Amihud-style)
    # Captures significant returns on low volume as potential overreaction
    # Using rolling 60-day median as a stable liquidity baseline to avoid noise
    med_val = val.rolling(60).median()
    vol_weighted_rev = -ret / (val / (med_val + 1e-12) + 1e-12)

    # 3. Composite Signal
    # Combine gap and reversal signals. Low window EMA (5) captures faster alpha,
    # addressing the stagnation identified in the previous generation.
    raw_alpha = ZSCORE(gap_norm) + ZSCORE(vol_weighted_rev)
    smoothed = EMA(raw_alpha, 5)

    # 4. Final cross-sectional ranking
    # Ensures the signal is robust for beta-neutral projection
    return RANK(smoothed)