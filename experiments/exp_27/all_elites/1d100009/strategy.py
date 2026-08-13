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
    usdrub = panel['usdrub'].unstack('secid')

    # Extended Parkinson volatility (60d) for more robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Relative volume: cube root rank-based scaling to dampen extreme volume spikes
    med_turnover = turnover.rolling(60).median()
    rel_vol = (turnover / (med_turnover + 1e-6)).pow(1/3)

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 60d window to capture sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # Microstructure gate: VWAP pressure (c-v) as an execution-cost proxy
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Path Quality: Low-based microstructure signal (IMIN) with 60d lookback
    path_quality = IMIN(l, 60) / 60

    # Macro-conditioned tilt: 40-bar trend of USDRUB to diversify alpha
    usd_trend = (usdrub / usdrub.shift(40)) - 1

    # Composite Alpha construction: added macro trend and volume dampening
    raw_signal = (intraday_pressure + res_norm + 0.5 * vwap_pressure + ZSCORE(path_quality)) * rel_vol * usd_trend
    
    # Temporal Smoothing: 60-bar decay balanced for turnover control
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)