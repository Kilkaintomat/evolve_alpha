from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson volatility (60d) for robust microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6

    # Relative volume: rank-based scaling ensures consistency across the cross-section
    med_turnover = turnover.rolling(60).median()
    rel_vol = ZSCORE(turnover / (med_turnover + 1e-6))

    # Idiosyncratic component: Beta residual using 60d window to capture sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # VWAP pressure (c-v) as a proxy for microstructure execution exhaustion
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # Dual-horizon reversal signals blending fast (10d) and medium (21d) reactions
    rev_10d = -1.0 * ZSCORE(c.pct_change(10) / vol_adj)
    rev_21d = -1.0 * ZSCORE(c.pct_change(21) / vol_adj)

    # Composite Alpha construction: focus on microstructure exhaustion and residual drift
    # ZSCORE components before aggregation to ensure equal influence on the final rank
    raw_signal = (res_norm + vwap_pressure + 0.5 * (rev_10d + rev_21d)) * rel_vol
    
    # Temporal Smoothing: 90-bar decay adjusted to balance churn and responsiveness
    # 90 bars provides a middle ground for turnover regularizer efficiency
    smoothed = DECAYLINEAR(raw_signal, 90)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)