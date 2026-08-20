from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and volume analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
    # Measures the cost of liquidity and captures microstructure friction
    amihud = (c / c_prev - 1.0).abs() / (val + 1e-6)

    # 2. Volume-weighted Overnight Gap: filters noise from low-turnover gaps
    # Larger volume during gap events suggests institutional information flow
    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))

    # 3. Microstructure exhaustion: Close to VWAP divergence
    # Normalized by rolling standard deviation to account for volatility clusters
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 4. Integrate signals: Combine into a unified signal using cross-sectional ranking
    # Each component provides a distinct angle on microstructure and liquidity
    # Negating the Amihud term because high illiquidity often leads to mean-reversion
    raw_signal = RANK(-RANK(amihud)) + RANK(gap) + RANK(pressure)

    # 5. Persistence Enforcement: 30-bar DECAYLINEAR
    # Shrinking window from 90 to 30 improves responsiveness while controlling turnover
    smoothed_alpha = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional ranking ensures stability and long-only compatibility
    return RANK(smoothed_alpha)