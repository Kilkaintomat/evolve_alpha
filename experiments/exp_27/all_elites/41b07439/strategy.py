from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Relative volume: detect abnormal trading activity that signals info diffusion
    med_turnover = turnover.rolling(60).median()
    rel_vol = turnover / (med_turnover + 1e-6)

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 250d window to align with simulator
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)

    # Composite Alpha: Combine microstructure pressure, residual, and trend consistency
    # Weight by relative volume to focus on high-participation points
    raw_signal = (intraday_pressure + ZSCORE(residual)) * rel_vol * trend_consistency
    
    # Temporal Smoothing: Use DECAYLINEAR(20) to balance signal persistence and turnover
    # Faster than EMA(60) to reduce rank autocorrelation and improve turnover metrics
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)