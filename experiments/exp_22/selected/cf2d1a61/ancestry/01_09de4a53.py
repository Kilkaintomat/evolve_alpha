from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market primitives for microstructure processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Mean reversion to VWAP
    # Deviation from vwap captures short-term over/underpricing
    vwap_dev = c / vwap - 1.0

    # 2. Dual-Leg Gap-Fill Mechanism
    # Gap captures structural inefficiency; split into overnight and intraday legs to isolate mean-reversion
    overnight_gap = (o / prev_c) - 1.0
    intraday_gap = (c / o) - 1.0
    gap_signal = overnight_gap - intraday_gap

    # 3. Path Quality: Distance to rolling high
    # Extended to 60-day window to capture slower trend-following components
    dist_high = c / TS_MAX(h, 60) - 1.0

    # 4. Abnormal Volume: Conviction filter
    # Scales signals by recent abnormal activity to avoid low-conviction noise
    abnormal_vol = TS_RANK(v, 20)

    # 5. Composite Signal Construction
    # Use RANK-based combination to ensure cross-sectional robustness
    # Abnormal volume acts as a multiplier to weight high-conviction microstructure moves
    raw_signal = (RANK(-vwap_dev) + RANK(gap_signal) + RANK(dist_high)) * abnormal_vol

    # 6. Smoothing: Reduced window (4 bars) to improve reactivity to residual returns
    # EMA(4) allows for quicker liquidation of ineffective signals reducing turnover cost
    smoothed = EMA(raw_signal, 4)

    # Final normalization into a cross-sectional ZSCORE
    # Ensures consistent cross-sectional distribution for the long-only engine
    return ZSCORE(smoothed)