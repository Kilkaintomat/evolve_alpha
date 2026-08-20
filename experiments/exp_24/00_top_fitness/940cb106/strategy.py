from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Construction
    # Estimate beta on 60-day window to strip market exposure; more responsive than 252
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday Spread Mechanism
    # Captures microstructure information asymmetry; ZSCORE normalizes cross-section
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Microstructure VWAP Divergence
    # Measures price pressure relative to execution cost
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Multi-Component Alpha Assembly
    # Combine idiosyncratic residual return, spread, and pressure
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)

    # 5. Volatility Normalization (Tail Robustness)
    # Normalize raw signal by rolling volatility to improve risk-adjusted performance
    vol = TS_STD(raw_signal, 60) + 1e-9
    vol_adj_signal = raw_signal / vol

    # 6. Optimized Smoothing for Agile Signals
    # Reduced windows (10, 40) from (20, 80) to lower rank autocorrelation/lags
    smoothed = EMA(EMA(vol_adj_signal, 10), 40)

    # 7. Final Ranking
    # Cross-sectional ordering for the long-only book harness
    return RANK(smoothed)