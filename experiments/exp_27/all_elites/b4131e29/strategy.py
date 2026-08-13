from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (60d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Relative volume: ZSCORE-based scaling for cross-sectional consistency
    med_turnover = turnover.rolling(60).median()
    rel_vol = ZSCORE(turnover / (med_turnover + 1e-6))

    # Idiosyncratic component: Beta residual using 60d window to capture sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # VWAP pressure (c-v) as a proxy for microstructure execution exhaustion
    vwap_pressure = ZSCORE((c - v) / (vol_adj + 1e-6))

    # Overnight gap return (open/prev_close - 1) captures microstructure anomalies
    overnight_gap = ZSCORE(o / c.shift(1) - 1)

    # Composite Alpha construction: focus on microstructure exhaustion, residual drift, and gap
    # Standardized components ensure equal influence
    raw_signal = (res_norm + vwap_pressure + overnight_gap) * rel_vol
    
    # Temporal Smoothing: 30-bar decay to improve responsiveness and RankICIR
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)