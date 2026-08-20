from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Overnight Gap: Captures early session reaction to overnight news.
    gap = (o / prev_c) - 1.0

    # 2. Parkinson Volatility Regime: Identify microstructure noise clusters.
    # Using rolling Parkinson measure to normalize signals by regime volatility.
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)

    # 3. Institutional Trend: 60-day return-volume correlation identifies conviction.
    flow_conviction = CORR(ret, v, 60)

    # 4. Composite Alpha Generation:
    # Interaction of overnight gap and institutional flow, gated by Parkinson volatility.
    # This suppresses alpha signal generation during high-microstructure-noise periods.
    raw_signal = (gap * flow_conviction) / (vol_regime + 1e-6)

    # 5. Temporal Smoothing: 90-bar EMA to maintain persistence and reduce churn.
    # Increased window to improve autocorrelation profile and signal stability.
    smoothed_alpha = EMA(raw_signal, 90)

    # 6. Final cross-sectional normalization: Robust distribution for beta-neutral projection.
    # Using ZSCORE of RANK to ensure stationarity across the universe.
    return ZSCORE(RANK(smoothed_alpha))