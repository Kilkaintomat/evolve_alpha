from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, ZSCORE, TS_MEAN, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Multi-horizon momentum to capture different decay stages
    m20 = (c / SHIFT(c, 20)) - 1
    m60 = (c / SHIFT(c, 60)) - 1
    m120 = (c / SHIFT(c, 120)) - 1
    momentum_blend = (0.5 * m60) + (0.3 * m20) + (0.2 * m120)

    # Microstructure: 5-day reversal to capture mean reversion in liquid stocks
    reversal = -1.0 * (c / SHIFT(c, 5) - 1)

    # Volatility proxy: relative daily range (Parkinson-ish) normalized by turnover
    range_vol = (h - l) / c
    relative_range = range_vol / (TS_MEAN(range_vol, 60) + 1e-9)

    # Macro Regime: Signed FX trend to handle regimes without outlier sensitivity
    # Using SIGN(DELTA) preserves directionality while ignoring nominal magnitude
    macro_regime = SIGN(DELTA(usdrub, 60))

    # Combine momentum, reversal, and microstructure-based volatility filter
    # The microstructure filter dampens high-volatility, lower-predictability regimes
    raw_alpha = (momentum_blend * macro_regime) + (0.5 * reversal)
    alpha_filtered = raw_alpha / (relative_range + 1e-9)

    # Smoothing: 40-day EMA to reduce turnover and align with persistence expectation
    smoothed = EMA(alpha_filtered, span=40)

    # Cross-sectional ZSCORE ensures robust relative ranking as required for beta-neutral books
    return ZSCORE(smoothed)