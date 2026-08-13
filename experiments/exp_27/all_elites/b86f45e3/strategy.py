from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight gap signal: captures institutional rebalancing
    gap = (o / c.shift(1) - 1)

    # 2. Beta-residual return: isolates stock-specific alpha
    # Extended beta window to 126 bars for structural stability
    beta = REGBETA(ret, mkt, 126)
    res_ret = ret - beta * mkt

    # 3. Volatility-adjusted residual: replace range-vol with TS_STD
    # 60-bar TS_STD provides a more stable denominator than (h-l)/c
    vol_adj = res_ret / (TS_STD(c, 60) + 1e-9)

    # 4. Combine signals with ZSCORE to ensure equal contribution
    # Removing liquidity weight multiplier to allow mid-cap signal survival
    alpha = ZSCORE(gap) + ZSCORE(vol_adj)

    # 5. Smooth the final factor to enforce persistence and lower turnover
    # Increased EMA to 45 bars to hit the optimal turnover/stability balance
    return EMA(alpha, 45)