from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, CORR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Beta-Residualization
    # Removes market exposure to focus on idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    resid_ret = ret - beta * mkt_ret

    # Parkinson volatility for adaptive scaling of microstructure measures
    parkinson_vol = (((np.log(h) - np.log(l))**2) / (4 * np.log(2))).rolling(60).mean().apply(np.sqrt) + 1e-9

    # 2. Institutional Flow Proxy
    # Capturing abnormal volume shocks relative to recent trend
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(resid_ret, vol_norm, 20)

    # 3. Microstructure Components
    # VWAP pressure and Overnight gaps, scaled by local volatility
    vwap_pressure = (c - vwap) / (c + 1e-9) / parkinson_vol
    gap = ((o / c_prev.clip(lower=1e-6)) - 1.0) / parkinson_vol

    # 4. Composite Alpha Generation
    # Non-linear interaction: only take signals when flow conviction is meaningful
    raw_signal = (vwap_pressure + gap) * flow_conviction

    # 5. Temporal Smoothing
    # Optimized span (40) to reduce turnover while maintaining lead-lag alignment
    smoothed = EMA(raw_signal, span=40)

    # 6. Cross-sectional rank ensures neutral projection convergence
    return ZSCORE(RANK(smoothed))