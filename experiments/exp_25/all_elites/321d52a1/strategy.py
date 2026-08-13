from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core pricing and volume metrics for microstructure analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
    # Using rank-based transformation to avoid outlier dominance in illiquid names
    amihud = RANK((c / c_prev - 1.0).abs() / (val + 1e-6))

    # 2. Volume-weighted Overnight Gap: filters noise from low-turnover gaps
    # Uses log-transformed relative volume to identify institutional information shocks
    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))

    # 3. Microstructure exhaustion: Close to VWAP divergence
    # Normalized by volatility to focus on anomalous deviations
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 4. Macro-regime conditioning: Multiplicative tilt by USDRUB trend
    # Captures macro-sensitivity and breaks correlation with style factors
    usdrub_trend = np.sign(usdrub - SHIFT(usdrub, 20))

    # 5. Integrate signals: Combine into a unified signal using cross-sectional ranking
    # Amalgamate components and apply the macro-tilt to focus factor exposure
    raw_signal = (RANK(-amihud) + RANK(gap) + RANK(pressure)) * usdrub_trend

    # 6. Persistence Enforcement: 10-bar DECAYLINEAR
    # Shortened window to 10 bars to increase signal responsiveness and reduce inertia
    smoothed_alpha = DECAYLINEAR(raw_signal, 10)

    # Final cross-sectional ranking for long-only book compatibility
    return RANK(smoothed_alpha)