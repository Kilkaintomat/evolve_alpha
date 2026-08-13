from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant price and volume data for cross-sectional processing
    # Using high, low, and adj_close to compute volatility and price trends
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Structural Momentum: IMAX/30 provides a recency-weighted trend signal
    trend = IMAX(h, 30) / 30

    # 2. Microstructure Signal: Parkinson Range volatility as a proxy for intraday price discovery
    # This captures price range extremes, providing more robust information than VWAP-based proxies
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    micro_signal = RANK(parkinson)

    # 3. Volatility Scaling: Inverse of 20-bar volatility normalization
    # This dampens signal intensity for high-risk assets, improving risk-adjusted performance
    vol = TS_STD(ret, 20).replace(0.0, np.nan)
    vol_scaling = 1.0 / (vol + 1e-9)

    # 4. Composite signal creation
    # Combining trend and microstructure signals, then weighting by volatility
    # We subtract the micro_signal to counteract momentum overshoot
    raw_signal = (RANK(trend) - micro_signal) * vol_scaling

    # 5. Decay-smoothing to reduce rank autocorrelation and turnover costs
    # 10-bar DECAYLINEAR increases responsiveness compared to the 20-bar EMA, 
    # essential for correcting the high autocorrelation of the parent lineage.
    return DECAYLINEAR(raw_signal, 10)