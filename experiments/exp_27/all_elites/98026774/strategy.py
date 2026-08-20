from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Decompose intraday and overnight components
    # Using residuals helps focus on microstructure behavior independent of total return
    intraday_ret = (c / o) - 1
    overnight_ret = (o / prev_c) - 1
    range_vol = (h / l) - 1 + 1e-6
    
    # Raw signal captures price discovery pressure
    raw_signal = (intraday_ret + overnight_ret) / range_vol

    # 2. Abnormal Volume Shock Mechanism
    # Normalize by trailing mean to capture relative volume spikes, avoiding size bias
    # This identifies institutional activity shifts rather than just large market caps
    rel_turnover = turnover / TS_MEAN(turnover, 20)
    weighted_signal = raw_signal * rel_turnover

    # 3. Temporal smoothing: adapt faster to market changes
    # 21 bars (roughly one trading month) provides enough persistence without excessive rigidity
    smoothed = DECAYLINEAR(weighted_signal, 21)

    # 4. Rank and ZScore for cross-sectional stability
    # Ensures the signal is well-behaved for the downstream beta-neutral projection
    return ZSCORE(RANK(smoothed))