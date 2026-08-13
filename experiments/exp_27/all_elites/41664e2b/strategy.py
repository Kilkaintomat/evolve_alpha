from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack pricing and liquidity primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid') + 1e-6

    # 1. Intraday volatility regime: Normalize overnight gap by intraday range
    # Using a 10-day rolling range for quicker adaptation to volatility regime shifts
    range_ = (h - l).rolling(10).mean() + 1e-6
    gap = (o / c.shift(1)) - 1
    vol_adj_gap = gap / range_

    # 2. Apply non-linear transform to dampen extreme gap outliers
    # SIGNEDPOWER(0.5) reduces sensitivity to extreme price events, stabilizing the ranking
    dampened_gap = SIGNEDPOWER(vol_adj_gap, 0.5)

    # 3. Liquidity Conditioning: Rank Amihud to bound liquidity influence
    # Amihud measures illiquidity; ranking it ensures a bounded signal across all regimes
    amihud = (ret.abs() / val).rolling(60).median()
    liquidity_score = RANK(amihud)

    # 4. Composite Signal: Interaction of gap and liquidity rank
    # Liquidity-conditioned gap allows the signal to favour liquid names in volatile regimes
    raw_signal = ZSCORE(dampened_gap) * (1 - liquidity_score)

    # 5. Temporal Smoothing: Apply aggressive decay to improve persistence
    # 10-day decay is much faster to align with the short information horizon (1.8 bars)
    smoothed = DECAYLINEAR(raw_signal, 10)

    # Final cross-sectional normalization provides a stable input for the B2 book
    return RANK(smoothed)