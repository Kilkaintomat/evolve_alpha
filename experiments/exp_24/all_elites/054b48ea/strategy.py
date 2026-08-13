from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Price-VWAP divergence (pressure) normalized by volume
    raw_pressure = (c - vw) / (c + 1e-9)
    pressure = raw_pressure * np.log(vol + 1.0)

    # 2. Overnight Alpha: Captures information gaps that intraday signals ignore
    gap = np.log(o / (prev_c + 1e-9))

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day)
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Volatility Filter: Parkinson range volatility (20-day) for normalization
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 5. Alpha Assembly: Multiplicative approach to enforce joint signal confirmation
    # Combining pressure (microstructure), gap (overnight), and res_ret (idiosyncratic)
    # Normalizing by range_vol dampens noise from high volatility regimes
    raw_signal = (ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(res_ret)) / (range_vol + 1e-6)

    # 6. Smoothing: 10-day EMA to balance signal reactivity and turnover
    # Increased responsiveness compared to previous 60-day window to capture short-term alpha
    smoothed = EMA(raw_signal, 10)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)