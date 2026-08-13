from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic Alpha: Beta-neutral residual return
    # Regression over a stable 252-day window to capture non-market-correlated price movement
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud Illiquidity Proxy
    # Captures microstructure friction, which often correlates with mean-reversion or risk premiums
    amihud = (residual_ret.abs() / (value + 1e-9)).rolling(60).median()
    
    # 3. Liquidity-Weighted Momentum
    # Use rank-transformed illiquidity to normalize the impact of frictions across the universe
    momentum = residual_ret.rolling(60).mean()
    raw_signal = momentum * RANK(amihud)
    
    # 4. Persistence Smoothing
    # Using DECAYLINEAR(60) forces the signal to prioritize persistent alpha over daily noise
    # This directly reduces signal_turnover_ann as required by the turnover_reg penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # 5. Final Cross-Sectional Ranking
    # ZSCORE ensures the distribution is stable for the portfolio construction harness
    return ZSCORE(smoothed_signal)