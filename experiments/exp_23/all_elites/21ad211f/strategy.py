from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SHIFT, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core components for cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: Normalized VWAP divergence
    # ZSCORE forces cross-sectional comparability
    micro = ZSCORE((vwap - c) / (c + 1e-6))

    # 2. Trend: 15-day intensity (faster than 40-day to catch regimes)
    # Normalizing trend components before subtraction ensures consistent impact
    up = (c > prev_c).astype(float) * vol
    dn = (c < prev_c).astype(float) * vol
    trend = ZSCORE(TS_MEAN(up, 15) - TS_MEAN(dn, 15))

    # 3. Overnight: Gap-to-volatility ratio
    # Differentiates between noise and structural gaps by normalizing with range vol
    gap = (o / prev_c) - 1.0
    gap_signal = ZSCORE(gap / (np.log(h / (l + 1e-9)) + 1e-6))

    # 4. Composite: Blend components with equalized cross-sectional weight
    # Composite signal construction avoids reliance on any single unstable metric
    raw_signal = (trend * 0.4 + micro * 0.3 + gap_signal * 0.3)

    # 5. Final output: Apply DECAYLINEAR to stabilize rankings against daily noise
    # The 5-bar window balances responsiveness with signal turnover regularizer
    final_factor = RANK(DECAYLINEAR(raw_signal, 5))

    return final_factor