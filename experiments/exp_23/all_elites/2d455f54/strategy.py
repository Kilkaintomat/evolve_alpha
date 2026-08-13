from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and return data from panel
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price using 21-day trading month window for consistency
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)

    # Microstructure component: overnight gap standardized
    gap = (c - o) / (o + 1e-8)
    
    # Liquidity component: rank-normalized volume ratio to mitigate outliers
    v_ratio = RANK(v / v.rolling(21, min_periods=10).mean())
    
    # Multi-factor synthetic: combine oscillator, gap, and liquidity intensity
    signal = (oscillator + gap) * v_ratio

    # Volatility normalization: adjust for risk using 21-day trailing standard deviation
    vol = TS_STD(ret, 21)
    scaled_signal = signal / (vol + 1e-8)

    # Apply EMA smoothing to cross-sectional ranks rather than raw signal
    # This reduces churn while preserving the ranking order
    smoothed_ranks = RANK(scaled_signal).ewm(span=5, adjust=False).mean()

    return smoothed_ranks