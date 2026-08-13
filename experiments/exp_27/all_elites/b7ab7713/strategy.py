from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)

    # Parkinson volatility for normalization (robust intraday measure)
    parkinson_vol = (((np.log(h) - np.log(l))**2) / (4 * np.log(2))).rolling(60).mean().apply(np.sqrt) + 1e-9

    # 1. Microstructure: Normalized VWAP deviation
    vwap_pressure = (c - vwap) / (c + 1e-9) / parkinson_vol

    # 2. Institutional Conviction: Flow conviction (Vol-shock adjusted correlation)
    # Normalizing volume by mean to focus on relative shifts
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 10)

    # 3. Overnight Risk Premia: Intraday gap reflection
    gap = ((o / c_prev.clip(lower=1e-6)) - 1.0) / parkinson_vol

    # 4. Composite Alpha Generation: Combine using flow as a conviction weight
    # Isolate flow as a multiplier to dampen noisy segments
    raw_signal = (vwap_pressure + gap) * flow_conviction

    # 5. Temporal Smoothing: Increased span to 60 to reduce turnover regularizer penalty
    smoothed = EMA(raw_signal, span=60)

    # 6. Cross-sectional rank ensures neutral projection convergence
    return ZSCORE(RANK(smoothed))