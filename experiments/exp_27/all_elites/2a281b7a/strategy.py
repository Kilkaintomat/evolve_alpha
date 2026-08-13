from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core financial primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Overnight Sentiment: Gap normalized by recent range to prevent extreme outlier days
    # Prevents high-volatility days from distorting cross-sectional ranking
    gap = (o / prev_c) - 1.0
    range_ = (panel['high'].unstack('secid') - panel['low'].unstack('secid')) / (c + 1e-6)
    norm_gap = gap / (range_.rolling(20).mean() + 1e-3)

    # 2. Institutional Conviction: Correlation of volume and returns
    # Identifies trend persistence via flow-price alignment
    flow_conviction = CORR(ret, v, 60)

    # 3. Liquidity Adjustment: Relative volume to value ratio
    # Direct liquidity proxy to weight signal against institutional participation levels
    liq_adj = (v / (v.rolling(60).mean() + 1e-6)) / (val / (val.rolling(60).mean() + 1e-6) + 1e-6)

    # 4. Composite Alpha: Interaction of gap, conviction, and liquidity weight
    # Simplified interaction terms to reduce noise observed in complex gating mechanisms
    raw_signal = norm_gap * flow_conviction * liq_adj

    # 5. Temporal Smoothing: 90-day EMA to balance signal persistence with turnover constraints
    # Faster than previous 180-day window to improve alpha capture while remaining stable
    smoothed_alpha = EMA(raw_signal, span=90)

    # Final cross-sectional ranking
    # Returns ZSCORE-normalized ranking for better beta-neutral projection stability
    return ZSCORE(RANK(smoothed_alpha))