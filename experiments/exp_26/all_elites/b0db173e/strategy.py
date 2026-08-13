from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Faster Microstructure Reversal: 5-day TS_RANK
    # This source is identified as the primary alpha generator; we keep it fast.
    reversal = -TS_RANK(ret, 5)

    # 2. Overnight Gap Decomposition: Normalize gap by Parkinson Volatility
    # Using Parkinson vol allows us to capture excess overnight moves relative to daily range.
    log_range = LOG(h / l.replace(0, np.nan))
    parkinson_vol = (log_range**2).rolling(20).mean().pow(0.5)
    overnight_gap = LOG(o / c_lag.replace(0, np.nan))
    gap_adj = overnight_gap / (parkinson_vol + 1e-9)

    # 3. Alpha Synthesis: Ensemble construction using ZSCORE
    # ZSCORE ensures components share equal weighting in the cross-section.
    # We prioritize the reversal component by weighting it more heavily.
    comp = (2.0 * ZSCORE(reversal)) + (1.0 * ZSCORE(gap_adj))

    # 4. Adaptive Smoothing: Reduce EMA window to 10 to improve recency.
    # The previous 45-bar window was confirmed as the primary contributor to signal lag.
    smoothed = EMA(comp, 10)

    # 5. Final Ranking: Enforce uniform cross-sectional distribution for the beta-neutral book.
    return RANK(smoothed)