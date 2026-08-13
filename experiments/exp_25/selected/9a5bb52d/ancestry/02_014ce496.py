from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')

    # Calculate microstructure signals: price change and intraday return
    # Use 20-day trend for consistency with established momentum anomalies
    price_diff = c - SHIFT(c, 20)
    intraday_return = (c - o) / o

    # Combine price-volume interplay using rank-transformed liquidity
    # This dampens the noise of raw turnover while retaining structural information
    liquidity_weight = RANK(v)
    momentum_signal = price_diff * liquidity_weight
    intraday_signal = intraday_return * liquidity_weight

    # Aggregate signals into a composite and apply smoothing to reduce churn
    # DECAYLINEAR acts as a recency-weighted stabilizer for the signal
    raw_signal = momentum_signal + (intraday_signal * 0.5)
    smoothed_signal = DECAYLINEAR(raw_signal, 20)

    # Cross-sectional standardization to stabilize rank distribution
    # ZSCORE forces the signal into a mean-zero, unit-variance space per bar
    return ZSCORE(smoothed_signal)