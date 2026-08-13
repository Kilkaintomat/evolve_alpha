from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for efficiency
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vw = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Market Neutralization: Use rolling regression instead of cumulative drift
    # This ensures stationarity in the idiosyncratic return component (252-day window)
    beta = REGBETA(ret, mkt_ret, 252)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. VWAP Divergence: Intraday microstructure pressure proxy
    pressure = (c - vw) / (c + 1e-9)
    
    # 3. Overnight Gap: Robust scaling using Rank to minimize outlier impact
    gap = RANK(o / prev_c - 1.0)
    
    # 4. Multi-Component Interaction: Summation of standardized anomaly signals
    # ZSCORE ensures components contribute equally to the final raw signal factor
    raw_signal = ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(resid_ret)
    
    # 5. Stability Layer: Use DECAYLINEAR over 60 bars to reduce churn
    # This addresses the high signal_turnover_ann observed in parent signals
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Rank: Final cross-sectional ordering for portfolio eligibility
    return RANK(smoothed)