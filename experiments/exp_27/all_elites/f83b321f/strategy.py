from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing and liquidity primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid') + 1e-6
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-conditioning: Calculate USDRUB trend (10-day return)
    # This tilt aims to reduce style correlation and capture regime-specific alpha
    fx_trend = usdrub.pct_change(10)
    
    # 2. Intraday volatility regime: Normalize overnight gap by intraday range
    # Use 10-day range for faster response to market volatility shifts
    range_ = (h - l).rolling(10).mean() + 1e-6
    gap = (o / c.shift(1)) - 1
    vol_adj_gap = gap / range_

    # 3. Liquidity Conditioning: Use RANK instead of raw inverse Amihud division
    # Amihud measures illiquidity; ranking it ensures a bounded signal across all regimes
    amihud = (ret.abs() / val).rolling(60).median()
    liquidity_score = RANK(amihud)

    # 4. Composite Signal: Interaction of gap, liquidity, and macro tilt
    # Macro tilt (fx_trend) conditions the gap signal on currency regime
    raw_signal = ZSCORE(vol_adj_gap * fx_trend) * (1 - liquidity_score)

    # 5. Temporal Smoothing: Apply shorter decay (15) to improve responsiveness
    # Reducing decay window targets high factor autocorrelation and IC decay
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Final cross-sectional normalization
    # Ensuring the signal is centered and scaled for stable beta-neutral projection
    return RANK(smoothed)