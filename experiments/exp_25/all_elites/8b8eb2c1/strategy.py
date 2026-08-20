from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure and volume analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Amihud Illiquidity (Price impact proxy): absolute return / value
    # Measures the cost of liquidity and captures microstructure friction
    amihud = (c / c_prev - 1.0).abs() / (val + 1e-6)

    # 2. Volume-weighted Overnight Gap: filters noise from low-turnover gaps
    # Scaling by relative volume highlights institutional information flow
    gap = (o / c_prev - 1.0) * np.log1p(vol / TS_MEAN(vol, 60))

    # 3. Microstructure exhaustion: Close to VWAP divergence
    # Normalized by rolling standard deviation to account for volatility clusters
    pressure = (vwap - c) / (TS_STD(c, 20) + 1e-6)

    # 4. Integrate signals: Combine into a unified signal using cross-sectional ranking
    # Negating the Amihud term because high illiquidity often leads to mean-reversion
    raw_signal = RANK(-RANK(amihud)) + RANK(gap) + RANK(pressure)

    # 5. Macro-Regime Conditioning: Multiplying by the 20-day trend of USDRUB
    # This forces the signal to flip based on FX macro-regimes to diversify style
    macro_trend = np.sign(usdrub - SHIFT(usdrub, 20))
    conditioned_signal = raw_signal * macro_trend

    # 6. Persistence Enforcement: 10-bar EMA
    # A shorter EMA window reduces inertia (factor_autocorr_raw) and improves responsiveness
    # faster signal decay decreases reliance on stale microstructure data.
    smoothed_alpha = EMA(conditioned_signal, 10)

    # Final cross-sectional ranking ensures stability and long-only compatibility
    return RANK(smoothed_alpha)