from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE, IMIN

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

    # Parkinson volatility (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based to detect abnormal trading activity
    med_turnover = turnover.rolling(60).median()
    rel_vol = RANK(turnover / (med_turnover + 1e-6))

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 60d window to capture faster sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # Microstructure gate: VWAP pressure as an execution-cost proxy
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Path Quality: Low-based microstructure signal (IMIN) integrated for regime awareness
    path_quality = IMIN(l, 20) / 20

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    trend_consistency = RSQUARE_T(c, 20)

    # Composite Alpha: Combine microstructure pressure, residual, and path quality
    # Additive structure with vol-normalization to minimize outlier sensitivity
    raw_signal = (intraday_pressure + res_norm + 0.5 * vwap_pressure + ZSCORE(path_quality)) * rel_vol * trend_consistency
    
    # Temporal Smoothing: 60-bar decay balances responsiveness with turnover regularizer
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)