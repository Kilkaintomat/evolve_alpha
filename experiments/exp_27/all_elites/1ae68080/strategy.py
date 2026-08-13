from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Parkinson Range Volatility (60-day window)
    # Normalizes price action by range to stabilize signal against regime shifts
    parkinson = (np.log(h / (l + 1e-9))**2 / (4 * np.log(2)))
    vol_norm = parkinson.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_norm

    # 2. Institutional liquidity and cost proxy (Amihud deviation)
    # Captures price impact as a function of liquidity, creating conviction-weighted alpha
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    liq_shock = ZSCORE(amihud)

    # 3. Residual drift to isolate alpha from broad market factors
    # Beta-residualization removes market exposure, forcing idiosyncratic signal capture
    beta = REGBETA(ret, mkt, 250)
    resid = ret - (beta.shift(1) * mkt)

    # 4. Composite signal combining microstructure, liquidity, and residual trends
    # Non-linear interaction helps separate the tails for the beta-neutral book
    raw_signal = (intraday_pressure + ZSCORE(resid.rolling(20).sum())) * (1 + liq_shock)

    # 5. Temporal Smoothing: Apply 90-bar DECAYLINEAR
    # Longer smoothing window reduces churn and aligns with 126-bar fitness windows
    smoothed = DECAYLINEAR(raw_signal, 90)

    # 6. Cross-Sectional Ranking
    # RANK ensures a stable, uniform distribution needed for the beta-neutral book projection
    return RANK(smoothed)