from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, RSQUARE_T, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Parkinson vol (20d) for responsive microstructure scaling
    parkinson_vol = (np.log(h / (l + 1e-9))**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6

    # Intraday pressure (c-o) normalized to isolate directional bias
    intraday_pressure = (c - o) / (vol_adj + 1e-6)

    # Idiosyncratic component: Beta residual using 250d window to align with simulator
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # Liquidity condition: filter signal by Amihud shock if liquidity is low
    amihud = ret.abs() / (turnover + 1e-6)
    liq_filter = (amihud.rolling(20).mean() < amihud.rolling(60).mean()).astype(float)

    # Dynamic trend consistency: use RSQUARE normalized by recent volatility
    trend_consistency = RSQUARE_T(c, 20) / (vol_adj + 1e-6)

    # Composite Alpha: Combine microstructure and residual, gated by liquidity filter
    # Scaled by trend consistency to focus on high-reliability signals
    raw_signal = (intraday_pressure + ZSCORE(residual)) * liq_filter * trend_consistency
    
    # Temporal Smoothing: Use EMA(60) to balance signal persistence and turnover
    smoothed = EMA(raw_signal, 60)

    # Final cross-sectional rank for stable beta-neutral book construction
    return RANK(smoothed)