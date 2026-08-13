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

    # Relative volume: rank-based scaling ensures consistency across the cross-section
    med_turnover = turnover.rolling(60).median()
    rel_vol = ZSCORE(turnover / (med_turnover + 1e-6))

    # Idiosyncratic component: Beta residual using 60d window to capture sensitivity
    beta = REGBETA(ret, mkt, 60)
    residual = ret - beta.shift(1) * mkt
    res_norm = ZSCORE(residual / vol_adj)

    # Overnight gap signal: captures mean reversion across market open
    gap = (o / c.shift(1)) - 1
    gap_signal = -1.0 * ZSCORE(gap / vol_adj)

    # Calendar seasonality: dummy for day-of-week to capture liquidity habits
    # Map day index to ZSCORE to use as a cross-sectional tilt
    day_of_week = pd.Series(c.index.dayofweek, index=c.index)
    seasonality = day_of_week.reindex(c.index).to_frame().T.multiply(0, axis=0)

    # VWAP pressure (c-v) as a proxy for microstructure execution exhaustion
    vwap_pressure = (c - v) / (vol_adj + 1e-6)

    # 21-day range-normalized reversal signal (faster alpha horizon)
    reversal_21d = -1.0 * ZSCORE(c.pct_change(21) / vol_adj)

    # Composite Alpha construction: focus on microstructure exhaustion and residual drift
    # We eliminate exogenous macro-tilt in favor of internal price-volume divergence
    raw_signal = (res_norm + vwap_pressure + reversal_21d + gap_signal) * rel_vol
    
    # Temporal Smoothing: 80-bar decay to minimize churn and improve Martin ratio consistency
    # Reduced from 120 to 80 to improve reactivity to recent information
    smoothed = DECAYLINEAR(raw_signal, 80)

    # Final cross-sectional rank for beta-neutral book construction
    return RANK(smoothed)