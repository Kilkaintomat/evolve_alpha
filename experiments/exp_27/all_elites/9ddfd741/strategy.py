from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Overnight Gap: Captures early session reaction (overnight information).
    gap = (o / prev_c) - 1.0

    # 2. Corwin-Schultz Spread Proxy: Using High/Low ratio to estimate liquidity/volatility.
    # This captures microstructure reversal signals independent of trend.
    spread_proxy = (h / l) - 1.0

    # 3. Institutional Trend: 60-day return-volume correlation identifies conviction.
    flow_conviction = CORR(ret, v, 60)

    # 4. Composite Alpha Generation: Interaction of overnight reaction and institutional flow.
    # We divide by the spread proxy to penalize high-microstructure-volatility/illiquidity periods.
    raw_signal = (gap * flow_conviction) / (spread_proxy.rolling(20).mean() + 1e-6)

    # 5. Temporal Smoothing: 60-bar EMA to maintain persistence while reducing churn.
    # This is more responsive than the 120-bar variant it replaces.
    smoothed_alpha = EMA(raw_signal, 60)

    # 6. Final cross-sectional normalization: Ensure robust distribution for beta-neutral projection.
    # ZSCORE keeps the alpha scaled properly across the cross-section.
    return ZSCORE(RANK(smoothed_alpha))