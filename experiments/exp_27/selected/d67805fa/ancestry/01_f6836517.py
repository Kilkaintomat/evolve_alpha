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

    # Idiosyncratic component: Beta residual using 250d window
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # Mean-reversion component: short-term trend reversal penalty
    mean_rev = -1.0 * (c / c.shift(3) - 1)

    # Composite Alpha: Combine microstructure pressure, residual rank, and mean-rev
    # Use RANK for residuals to neutralize beta estimation error impact
    raw_signal = (intraday_pressure + RANK(residual) + RANK(mean_rev)) * rel_vol
    
    # Temporal Smoothing: Use DECAYLINEAR(60) to balance turnover and signal persistence
    # 60-bar smoothing reduces churn significantly compared to 20-bar variants
    smoothed = DECAYLINEAR(raw_signal, 60)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)