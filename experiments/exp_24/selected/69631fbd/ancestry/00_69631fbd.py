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

    # 1. Microstructure: Volume-weighted Price-VWAP divergence (pressure)
    raw_pressure = (c - vw) / (c + 1e-9)
    pressure = raw_pressure * np.log(vol + 1.0)

    # 2. Overnight Alpha: Gap return (Open/PrevClose). Captures overnight sentiment independent of VWAP discovery
    gap = (o - prev_c) / (prev_c + 1e-9)

    # 3. Idiosyncratic Alpha: Faster beta-neutral residual return (20-day window)
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 4. Dynamic Volatility Regime: Ratio of 5-day to 60-day Parkinson range volatility
    # This conditioning helps dampen signals during volatile shifts.
    p_vol = (np.log(h / (lo + 1e-9))**2)
    vol_short = p_vol.rolling(5, min_periods=2).mean()
    vol_long = p_vol.rolling(60, min_periods=20).mean()
    vol_ratio = vol_short / (vol_long + 1e-6)

    # 5. Alpha Assembly: Weighted combination with regime conditioning
    # Favoring the stability of res_ret and adding the gap signal leg
    raw_signal = (0.5 * ZSCORE(res_ret) + 0.3 * ZSCORE(pressure) + 0.2 * ZSCORE(gap))
    scaled_signal = raw_signal / (vol_ratio + 0.5)

    # 6. Smoothing: 30-day EMA to balance signal reactivity and turnover
    # Reduced window size to improve agility and reduce lag in signal generation
    smoothed = EMA(scaled_signal, 30)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)