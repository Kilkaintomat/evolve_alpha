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
    c_prev = c.shift(1)

    # Parkinson volatility (60d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based scaling ensures consistency
    med_turnover = turnover.rolling(60).median()
    rel_vol = ZSCORE(turnover / (med_turnover + 1e-6))

    # Idiosyncratic component: Beta residual
    beta = REGBETA(ret, mkt, 60)
    res_norm = ZSCORE((ret - beta.shift(1) * mkt) / vol_adj)

    # Microstructure features: decompose into overnight and intraday components
    overnight_gap = (o / c_prev) - 1
    intraday_drift = (c / o) - 1
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Composite Alpha construction: focus on microstructure exhaustion and residual drift
    # ZSCORE components before summation to ensure equal influence
    raw_signal = (res_norm + ZSCORE(overnight_gap) + ZSCORE(intraday_drift) + ZSCORE(vwap_pressure)) * rel_vol
    
    # Temporal Smoothing: 30-bar decay to improve responsiveness to intraday shifts
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)