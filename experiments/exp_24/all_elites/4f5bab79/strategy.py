from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')

    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
    # Normalizing with log-volume to prioritize high-conviction trades
    raw_pressure = (c - vw) / (c + 1e-9)
    pressure = raw_pressure * np.log(vol + 1.0)

    # 2. Non-linear interaction: Capture liquidity-pressure exhaustion regimes
    # TS_CORR identifies when price pressure and volume dynamics diverge
    exhaustion = TS_CORR(raw_pressure, vol, 20)

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
    # Shortening the window captures faster beta fluctuations for better neutrality
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Volatility Filter: Parkinson range volatility (20-day) to normalize signal friction
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()

    # 5. Alpha Assembly: Combine components with non-linear weighting
    # Combine pressure-volume interaction with residual returns
    raw_signal = (ZSCORE(pressure) + ZSCORE(exhaustion) + ZSCORE(res_ret)) / (range_vol + 1e-6)

    # 6. Smoothing: 60-day EMA to balance signal reactivity and turnover
    # Aligning with turnover targets and reducing autocorrelated churn
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)