from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MAX, TS_MIN, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional VWAP pressure signal, weighted by relative volume
    # Normalizing by median ADV to ensure liquid names are prioritized
    adv = val.rolling(60).median()
    rel_vol = val / adv.replace(0.0, np.nan)
    vwap_pressure = (vwap - c) / (c + 1e-9) * rel_vol

    # 2. Faster intraday/overnight reversal: 5-day return inverse
    # Captured as a rank-based measure to avoid magnitude-based noise
    rev_signal = -RANK(ret.rolling(5).sum())

    # 3. Vol-of-vol filter (Parkinson range proxy)
    # Suppress signal during high-noise periods where mean-reversion is less reliable
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(20).mean()))

    # 4. Structural Trend: Distance to 252-day high
    # Provides exhaustion context for the short-term reversal signal
    dist_high = (c / TS_MAX(c, 252).replace(0.0, np.nan)) - 1.0

    # 5. Composite construction: Combining microstructure, reversal, and trend
    # Multiplied by vol_filter to reduce weight in unstable regimes
    raw_signal = (ZSCORE(vwap_pressure) + rev_signal + RANK(dist_high)) * vol_filter

    # 6. Smoothing and final ranking
    # Reduced decay window to 15 to capture transient alpha more aggressively
    # while remaining within turnover constraints.
    return RANK(DECAYLINEAR(raw_signal, 15))