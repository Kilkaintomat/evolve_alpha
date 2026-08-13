from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Price Efficiency: 120-day high recency to capture longer-term trends.
    # Using DECAYLINEAR to prioritize recent price action persistence.
    price_eff = DECAYLINEAR(IMAX(h, 60) / 60.0, 60)

    # 2. Intraday Gap Intensity: Captures overnight information divergence.
    # Normalizing relative to closing price to keep the feature scale stable.
    gap = (o - c_prev) / c_prev
    
    # 3. Normalized Volume Intensity: Log-transform mitigates outlier impact.
    # Using a 128-day window for mean volume to establish a stable reference.
    vol_norm = np.log(v + 1) / np.log(SMA_CN(v, 128, 1) + 1)

    # 4. Volatility Normalization: Parkinson-range range-based volatility.
    # Expanded lookback (128 days) for regime-consistent scaling.
    vol_range = (h - l) / c
    vol_stable = SMA_CN(vol_range, 128, 1)

    # 5. Combined Factor: Liquidity and gap-aware momentum.
    # The interaction between efficiency, gap, and volume creates a multi-dimensional signal.
    # Epsilon padding ensures mathematical robustness against zero-division.
    factor = (price_eff * gap * vol_norm) / (vol_stable + 1e-9)

    return factor