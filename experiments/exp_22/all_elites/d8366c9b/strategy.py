from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    # c: close, h: high, v: volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate 60-day price efficiency score (Aroon-style recency of highs).
    # Using a stable lookback improves signal stability.
    price_eff = IMAX(h, 60) / 60.0

    # Abnormal volume calculation (relative to 60-day mean).
    # This captures microstructure intensity and potential liquidity gaps.
    vol_norm = v / (SMA_CN(v, 60, 1) + 1e-9)

    # Expanded volatility normalization (128-day window) to ensure regime-consistency.
    # This prevents the factor from over-reacting during transient volatility spikes.
    vol = TS_STD(c.pct_change(1), 128)
    
    # Liquidity-aware intensity signal: price efficiency scaled by relative volume and volatility.
    raw_factor = (price_eff * vol_norm) / (vol + 1e-9)

    # Apply DECAYLINEAR smoothing (20-bar window) to reduce signal turnover.
    # This penalizes high-frequency noise and forces the model to capture more persistent trends.
    smoothed_factor = DECAYLINEAR(raw_factor, 20)

    return smoothed_factor