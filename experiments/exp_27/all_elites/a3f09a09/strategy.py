from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Normalized daily returns (intraday and overnight gaps)
    # Normalizing by high-low range to focus on information vs noise
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    range_vol = (h / l) - 1 + 1e-6
    raw_signal = (intraday_ret + overnight_ret) / range_vol

    # 2. Liquidity weighting: Identify abnormal volume shocks instead of pure size
    # Dividing turnover by its 20-day mean isolates momentum in liquidity flow
    turnover_ma = TS_MEAN(t, 20)
    liquidity_shock = t / (turnover_ma + 1e-9)
    weighted_signal = raw_signal * liquidity_shock

    # 3. Temporal smoothing to reduce churn while maintaining responsiveness
    # 30-bar DECAYLINEAR reduces excessive persistence from the 63-bar version
    smoothed = DECAYLINEAR(weighted_signal, 30)

    # 4. Rank and ZScore for cross-sectional stability
    # Ensures the signal is well-behaved for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))