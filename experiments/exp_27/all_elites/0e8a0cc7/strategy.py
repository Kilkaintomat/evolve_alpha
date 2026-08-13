from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for rapid vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight gap: (Open - Prev Close) / Prev Close
    # Captures microstructure overnight price shifts
    gap = (o - prev_c) / prev_c.clip(lower=1e-6)

    # 2. Volatility normalization using simple daily return variance proxy
    # Normalizing by volatility prevents gaps in high-vol regimes from dominating the ranking
    gap_vol_norm = gap / (TS_MEAN(np.abs(ret), 20) + 1e-4)

    # 3. Volume-weighting to filter out illiquid (noisy) gaps
    # Only gaps with significant turnover are reliable indicators
    v_weighted_gap = gap_vol_norm / (turnover + 1e-4)

    # 4. Cross-sectional conditioning using ZSCORE of returns
    # Replacing global market-return scalar with cross-sectional relative sensitivity
    # ZSCORE(ret) provides a locally neutral measure of market-relative strength
    raw_signal = v_weighted_gap * (1 - ZSCORE(ret))

    # 5. Fast decay smoothing to capture transient alpha
    # Short window (8 bars) ensures reversal is captured before alpha decay
    smoothed_signal = DECAYLINEAR(raw_signal, 8)

    # 6. RANKing ensures well-behaved cross-sectional input for the beta-neutral book
    # Negative sign captures the mean-reversion characteristic of overnight gaps
    return -1 * RANK(smoothed_signal)