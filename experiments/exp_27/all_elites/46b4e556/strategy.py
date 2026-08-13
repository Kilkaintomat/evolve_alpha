from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP pressure normalized by 20-day close vol
    # Divergence from VWAP captures institutional execution impact
    vol_20 = TS_STD(close, 20) + 1e-9
    vwap_pressure = (close / vwap - 1) / vol_20

    # 2. Path Quality: Volatility-adjusted trend using Parkinson Range
    # Parkinson is a robust intraday volatility measure
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_regime = EMA(parkinson, 20) + 1e-9
    
    # 3. Flow Proxy: Return-Volume correlation (60-bar)
    # Institutional persistence indicator
    flow = CORR(ret, vol, 60)

    # 4. Composite Alpha generation
    # Combine price-volume interplay with microstructure pressure
    raw_signal = (vwap_pressure * flow) / vol_regime

    # 5. Temporal Smoothing: EMA(25) to manage recency and churn
    # 25 bars matches the observed IC decay horizon (11.7) better than 60
    smoothed = EMA(raw_signal, 25)

    # Final cross-sectional ranking to ensure beta-neutral projection compatibility
    return ZSCORE(RANK(smoothed))