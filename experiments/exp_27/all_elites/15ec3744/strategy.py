from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid') + 1e-6
    brent = panel['brent'].unstack('secid')
    
    # 1. Microstructure: Normalized Amihud liquidity (idiosyncratic impact)
    # ZSCORE instead of raw division prevents outlier dominance in the denominator
    amihud = ZSCORE((ret.abs() / val).rolling(60).median())

    # 2. Momentum Component: Intraday-range conditioned overnight gap
    # Scaling by range captures volatility-adjusted rebalancing
    range_ = h - l + 1e-9
    gap = (o / c.shift(1)) - 1
    gap_signal = gap / range_

    # 3. Macro-Conditioned Interaction
    # Brent return modulates momentum intensity to capture macro-regime shifts
    brent_trend = brent.diff(5).rolling(20).mean()
    raw_signal = (gap_signal / (amihud + 1e-9)) * brent_trend

    # 4. Temporal smoothing (60-day DECAYLINEAR)
    # Reduces turnover and forces alignment with the beta-neutral book constraints
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Final cross-sectional normalization provides stable inputs
    # ZSCORE ensures intensity is maintained, unlike pure RANK which flattens the distribution
    return ZSCORE(smoothed)