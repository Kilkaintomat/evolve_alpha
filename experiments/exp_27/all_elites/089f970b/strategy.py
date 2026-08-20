from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Magnitude-Adjusted Overnight Gap: Scale gap by recent price range to reduce noise
    range_ = (h - l) / (c + 1e-9)
    gap = (o - prev_c) / (prev_c + 1e-9)
    scaled_gap = gap / (range_.rolling(20).mean() + 1e-6)

    # 2. Dynamic Volatility Regime: Use ZSCORE of Parkinson vol to normalize by regime-relative noise
    parkinson = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_regime = ZSCORE(EMA(parkinson, span=40))

    # 3. Institutional Trend: 60-day flow conviction for alpha alignment
    flow_conviction = CORR(ret, v, 60)

    # 4. Composite Alpha Generation: Interaction of adjusted gap and institutional flow
    # Gated by dynamic volatility regime to suppress noise in high-vol periods
    # The division by (vol_regime + 2) shifts the denominator to be strictly positive
    raw_signal = (scaled_gap * flow_conviction) / (vol_regime + 2.0)

    # 5. Temporal Smoothing: 45-bar EMA for balanced responsiveness and turnover persistence
    smoothed_alpha = EMA(raw_signal, 45)

    # 6. Final cross-sectional normalization: Robust distribution for beta-neutral projection
    # ZSCORE(RANK) ensures the factor is stationary and outlier-resilient across the universe
    return ZSCORE(RANK(smoothed_alpha))