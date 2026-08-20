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
    c_prev = c.shift(1)
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (60d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based scaling ensures consistency across the cross-section
    med_turnover = turnover.rolling(60).median()
    rel_vol = ZSCORE(turnover / (med_turnover + 1e-6))

    # Idiosyncratic component: Beta residual using 60d window
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # VWAP pressure (c-v) as a proxy for microstructure execution exhaustion
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Microstructure anomaly: Overnight gap return, mean-reverting
    overnight_gap = -(o / c_prev - 1.0)

    # 10-day range-normalized reversal signal (faster alpha horizon)
    reversal_10d = -1.0 * ZSCORE(c.pct_change(10) / vol_adj)

    # Composite Alpha construction: focus on microstructure exhaustion, residuals, and overnight noise
    # We utilize ZSCORE to ensure components contribute symmetrically
    raw_signal = (res_norm + vwap_pressure + ZSCORE(overnight_gap) + reversal_10d) * rel_vol
    
    # Temporal Smoothing: 60-bar decay to balance signal responsiveness and turnover churn
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)