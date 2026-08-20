from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Beta-Neutral Alpha Construction
    # Estimate beta on 60-day window to strip market exposure from returns
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Overnight vs Intraday Spread Mechanism
    # Captures microstructure information asymmetry (gap vs intraday drift)
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Microstructure VWAP Divergence
    # Measures price pressure relative to execution cost benchmarks
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Multi-Component Alpha Assembly
    # Combine idiosyncratic residual return, spread, and pressure
    raw_signal = (0.4 * ZSCORE(res_ret) + 0.3 * spread + 0.3 * pressure)

    # 5. Recursive Smoothing for Turnover Reduction
    # Dual-pass EMA minimizes churn while preserving recent directionality
    # 80-bar EMA provides structural stability
    smoothed = EMA(EMA(raw_signal, 20), 80)

    # 6. Final Ranking
    # Cross-sectional ordering for the long-only book harness
    return RANK(smoothed)