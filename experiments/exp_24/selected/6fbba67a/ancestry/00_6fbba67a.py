from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input fields for cross-sectional processing
    # Using adj_close for momentum and returns to maintain continuity
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')

    # Microstructure: VWAP divergence captures short-term price pressure
    pressure = (c - vw) / (c + 1e-9)

    # Relative Volume: Normalize volume contribution to prevent outliers
    rel_vol = RANK(v)

    # Residual Alpha: Idiosyncratic returns neutral to market beta
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # Gap Signals: Capture overnight vs intraday price behavior
    overnight = (o / c.shift(1) + 1e-9) - 1.0
    intraday = (c / o + 1e-9) - 1.0
    gap = overnight - intraday

    # Combine signals with rank-normalized volume weighting
    # Each signal is Z-scored to ensure equal contribution
    raw_signal = (ZSCORE(pressure) + ZSCORE(res_ret) + ZSCORE(gap)) / (rel_vol + 0.1)

    # Risk Management: Volatility-based capping
    # Use look-back max to identify and dampen signals in stocks entering drawdown
    roll_max = TS_MAX(c, 252)
    drawdown_factor = (c / (roll_max + 1e-9))

    # Parkinson Range Volatility for adaptive scaling
    range_vol = (np.log(h / (lo + 1e-9))**2).rolling(20, min_periods=5).mean()
    
    # Final signal assembly with risk-adjustment
    final_signal = (raw_signal * drawdown_factor) / (range_vol + 1e-6)

    # Smoothing: Increase to 40-day EWMA to reduce turnover/autocorrelation
    smoothed = EMA(final_signal, 40)

    # Final cross-sectional ranking
    return RANK(smoothed)