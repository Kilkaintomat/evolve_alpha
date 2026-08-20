from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, CORR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson Range Volatility: Identify tradable regimes
    # Captured as price range normalized by close, smoothed to detect volatility clusters
    parkinson = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_regime = EMA(parkinson, span=60)

    # 2. Path Quality Component: Volatility-adjusted trend strength
    # Measures the stability of returns relative to their dispersion, avoiding noisy mean reversion
    path_quality = TS_MEAN(ret, 20) / (TS_STD(ret, 20) + 1e-6)

    # 3. Flow Proxy: Return-Volume correlation (60-bar window)
    # Captures broader institutional trend-following dynamics
    flow_long = CORR(ret, vol, 60)

    # 4. Composite Alpha Generation
    # Interaction of path quality and flow proxy gated by Parkinson volatility to suppress noise
    raw_signal = flow_long * path_quality / (vol_regime + 1e-9)

    # 5. Long-Horizon Smoothing
    # Aggressive 60-bar EMA smoothing forces lower churn and higher signal conviction
    smoothed = EMA(raw_signal, span=60)

    # 6. Final cross-sectional ranking
    # Rank ensures stationarity and robustness in beta-neutral cross-sectional projections
    return RANK(smoothed)