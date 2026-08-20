from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing and liquidity primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid') + 1e-6

    # 1. Intraday volatility regime: Normalize overnight gap by intraday range
    # High-Low range acts as a volatility scalar to normalize the gap impact
    range_ = (h - l).rolling(20).mean() + 1e-6
    gap = (o / c.shift(1)) - 1
    vol_adj_gap = gap / range_

    # 2. Liquidity Conditioning: Use RANK instead of raw inverse Amihud division
    # Amihud measures illiquidity; ranking it ensures a bounded signal across all regimes
    amihud = (ret.abs() / val).rolling(60).median()
    liquidity_score = RANK(amihud)

    # 3. Composite Signal: Interaction of gap and liquidity rank
    # Liquidity-conditioned gap allows the signal to favour liquid names in volatile regimes
    raw_signal = ZSCORE(vol_adj_gap) * (1 - liquidity_score)

    # 4. Temporal Smoothing: Apply moderate decay to improve persistence
    # 40-day decay is shorter than original 60 to allow faster adjustment to regimes
    smoothed = DECAYLINEAR(raw_signal, 40)

    # Final cross-sectional normalization
    # Ensuring the signal is centered and scaled for stable beta-neutral projection
    return RANK(smoothed)