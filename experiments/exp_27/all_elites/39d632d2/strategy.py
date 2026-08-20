from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    close_lag = close.shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP pressure
    # Divergence from VWAP captures institutional execution impact
    vwap_pressure = (close / vwap - 1)

    # 2. Overnight Gap component
    # Distinct source of information unrelated to intraday microstructure
    gap = (open_p / close_lag - 1)

    # 3. Path Quality: Volatility-adjusted trend using Parkinson Range
    # Parkinson is a robust intraday volatility measure, normalized to be stable
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_regime = ZSCORE(parkinson)
    
    # 4. Flow Proxy: Return-Volume correlation (60-bar)
    # Institutional persistence indicator, kept to capture flow dynamics
    flow = CORR(ret, vol, 60)

    # 5. Composite Alpha generation
    # combine microstructure pressure, flow, and gap; dampen by range volatility
    raw_signal = (vwap_pressure * flow) + (gap / (vol_regime + 1e-9))

    # 6. Temporal Smoothing: EMA(60) to manage recency and churn
    # Longer window reduces turnover and improves signal persistence
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional ranking to ensure beta-neutral projection compatibility
    return ZSCORE(RANK(smoothed))