from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, TS_RANK, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return using 90-bar beta-neutralization
    # Isolates firm-specific momentum from broader market moves
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Rank-based trend conviction to replace brittle linear slope
    # TS_RANK over 60 days provides a stable, magnitude-invariant trend score
    trend_conviction = TS_RANK(resid_ret, 60)
    
    # 3. Amihud Illiquidity filter normalized by RANK to prevent outlier spikes
    # Prevents conviction from being dominated by extreme volatility in illiquid names
    amihud = (ret.abs() / (val + 1e-12)).rolling(60).mean()
    liquidity_filter = RANK(amihud)
    
    # 4. Composite signal combining idiosyncratic trend and liquidity filter
    # Using rank-based conviction improves sign stability across regimes
    raw_signal = trend_conviction / (liquidity_filter + 0.1)
    
    # 5. Smooth with a 200-bar EMA to enforce persistence and lower turnover
    # Matches the goal of reducing signal turnover below 10x
    smoothed_signal = EMA(raw_signal, 200)
    
    # 6. Final cross-sectional normalization via ZSCORE to maintain distribution
    # Provides consistent gradient spacing for the downstream optimizer
    return ZSCORE(smoothed_signal)