from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel components for transformation
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Beta-neutralization: Remove market sensitivity (REGBETA is robust for cross-sectional consistency)
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Microstructure: Order-flow imbalance captures buying/selling pressure within the daily range
    # Helps differentiate price trend from simple noise
    imbalance = ((c - l) - (h - c)) / (h - l + 1e-9)

    # 3. Volatility dampening: Parkinson volatility range proxy
    # Better at capturing intraday risk than standard deviation of returns
    parkinson = (np.log(h / l) ** 2)
    
    # 4. Momentum component: 40-day momentum, neutral to the market
    mom = EMA(resid_ret, 40)

    # 5. Composite signal construction
    # Combine momentum, order-flow sentiment, and penalize volatility using RANK for stability
    # RANK ensures cross-sectional uniformity across the 50-stock universe
    raw_signal = RANK(mom) + RANK(imbalance) - RANK(parkinson)

    # 6. Final smoothing: 10-day decay to improve responsiveness to short-term alpha signals
    # Balances the turnover regularizer penalty with signal accuracy
    final_factor = DECAYLINEAR(raw_signal, 10)
    
    return final_factor