from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residualize returns (10-day window) to isolate idiosyncratic alpha
    # This removes market beta, focusing the factor on stock-specific performance
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    mom = EMA(res_ret, 10)

    # 2. Corwin-Schultz spread estimator as a liquidity-risk proxy
    # Measures the cost of trading based on daily high/low ratios
    ratio = np.log(h / l).rolling(2).max()
    spread = (3 * (1 - np.sqrt(2)) * np.sqrt(ratio)) / (np.sqrt(2) - 1)

    # 3. Combine momentum with inverse spread to prioritize low-friction stocks
    # Ranking the components ensures robustness against extreme outliers
    alpha = RANK(mom) / (RANK(spread).replace(0.0, np.nan) + 0.1)

    # 4. Final rank normalization to stabilize weights and reduce churn
    # Smoothing with a short window balances signal decay with turnover control
    final_factor = RANK(EMA(alpha, 10))

    return final_factor