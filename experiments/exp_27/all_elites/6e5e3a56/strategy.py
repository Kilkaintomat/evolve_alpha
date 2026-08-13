from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, CORR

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

    # 1. Microstructure: Asymmetric VWAP pressure
    # Divergence from VWAP captures institutional execution impact; volume sign adds asymmetry
    pressure_raw = (close / vwap - 1)
    vol_delta = np.sign(vol - vol.rolling(20).mean())
    vwap_pressure = pressure_raw * np.where(np.isnan(vol_delta), 1, vol_delta)

    # 2. Overnight Gap component
    gap = (open_p / close_lag - 1)

    # 3. Path Quality: Stable volatility regime
    # Parkinson range measure with a floor to prevent explosion in low-vol regimes
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_regime = 0.5 * parkinson.rolling(20).mean() + 0.1 
    
    # 4. Flow Proxy: Return-Volume correlation (60-bar)
    flow = CORR(ret, vol, 60)

    # 5. Composite Alpha generation with orthogonalized components
    # Standardizing each component before combination ensures equal contribution
    s1 = ZSCORE(vwap_pressure)
    s2 = ZSCORE(flow)
    s3 = ZSCORE(gap)
    
    # Combine with stable volatility normalization
    raw_signal = (s1 * s2 + s3) / vol_regime

    # 6. Temporal Smoothing: EMA(60) to balance recency and churn
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional ranking to ensure beta-neutral projection compatibility
    return ZSCORE(RANK(smoothed))