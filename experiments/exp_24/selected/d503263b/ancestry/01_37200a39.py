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

    # 1. Beta-Neutral Alpha Construction: 60-day window to strip market exposure
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Microstructure: Overnight vs Intraday Spread Mechanism
    # Captured as ZSCORE to normalize cross-sectional differences
    overnight = (o - prev_c) / (prev_c + 1e-9)
    intraday = (c - o) / (o + 1e-9)
    spread = ZSCORE(overnight - intraday)

    # 3. Microstructure VWAP Divergence: Execution benchmark pressure
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 4. Multi-Component Alpha Assembly
    # Rank-transforming individual components ensures robustness against extreme outliers
    raw_signal = (0.4 * RANK(res_ret) + 0.3 * RANK(spread) + 0.3 * RANK(pressure))

    # 5. Recursive Smoothing for Turnover Reduction
    # Reduced the 80-bar smoothing to 30-bar EMA to improve signal agility
    # and decrease extreme rank autocorrelation while keeping the turnover low
    smoothed = EMA(EMA(raw_signal, 20), 30)

    # 6. Final Ranking for the cross-sectional harness
    return RANK(smoothed)