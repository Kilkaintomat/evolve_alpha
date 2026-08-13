from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, CORR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation captures execution pressure
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Flow conviction (Vol-shock adjusted correlation)
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Amihud Liquidity Filter: Robust measure to separate flow from noise
    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liquidity_filter = 1.0 / (amihud + 1e-9)

    # 5. Composite Alpha Generation: Combine with rank-based intensity
    # Use SIGNEDPOWER to preserve tail discrimination without saturation
    raw_signal = (vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter)
    
    # 6. Parkinson Scaling: More robust intraday risk normalization
    parkinson_vol = (((np.log(h) - np.log(l))**2) / (4 * np.log(2))).rolling(60).mean().apply(np.sqrt)
    scaled_signal = raw_signal / (parkinson_vol + 1e-9)

    # 7. Temporal Smoothing: Reduced window to 10 to match short IC decay horizon
    # This balances response time with signal persistence
    smoothed = EMA(scaled_signal, span=10)

    # 8. Return cross-sectional rank for stable projection
    return ZSCORE(RANK(smoothed))