from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, DECAYLINEAR, REGBETA, CORR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and returns
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Overnight vs Intraday Decomposition
    # Overnight gap captures reaction to news; intraday captures trading flow
    overnight = (o / c_prev) - 1
    intraday = (c / o) - 1
    
    # 2. Volume-Price Divergence: CORR(ret, vol) over 20 days
    # High correlation implies volume supports the trend
    vol_div = CORR(ret, v, 20)
    
    # 3. Composite Momentum Signal
    # Combine gap behavior with volume-supported price trends
    # DecayLinear smooths the signal to reduce turnover
    raw_mom = DECAYLINEAR(ret, 20)
    signal = (overnight + intraday) * vol_div * raw_mom
    
    # 4. Beta-Neutralization (60-day window for faster adaptation)
    # Stripping market exposure to focus on idiosyncratic residual returns
    beta = REGBETA(signal, mkt, 60)
    residual = signal - beta.shift(1) * mkt
    
    # 5. Final Cross-sectional Ranking
    # Rank ensures stationarity and provides the final alpha matrix
    return RANK(residual)