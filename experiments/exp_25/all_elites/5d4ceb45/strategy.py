from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SIGNEDPOWER, TS_STD, SHIFT, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack close and open for price-based signal components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')

    # 1. Non-linear intraday pressure: (Close - VWAP) / Close with SIGNEDPOWER curvature
    # SIGNEDPOWER(1.5) focuses the signal on extreme liquidity imbalances
    raw_pressure = (c - vwap) / (c + 1e-9)
    intraday_pressure = ZSCORE(SIGNEDPOWER(raw_pressure, 1.5))

    # 2. Volatility-floor normalized overnight gap
    # Prevents signal explosion in calm markets by using a constant floor in volatility normalization
    raw_gap = (o / (c_prev + 1e-9)) - 1.0
    gap_vol = TS_STD(raw_gap, 20) + 0.005
    gap = ZSCORE(raw_gap / gap_vol)

    # 3. Additive signal fusion 
    # Combining components additively after Z-scoring ensures balanced influence across the cross-section
    raw_signal = intraday_pressure + gap

    # 4. Smoothing to stabilize turnover
    # Using EMA(20) to capture persistent alpha trends while keeping rank autocorrelation high
    smoothed_alpha = EMA(raw_signal, 20)

    # Return the final ranked cross-section for the long-only book
    return RANK(smoothed_alpha)