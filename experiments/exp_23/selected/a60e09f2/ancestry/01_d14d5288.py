from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking needed data for vectorized computation
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Calculate beta-residual momentum to isolate idiosyncratic alpha
    # Uses 252-day window to maintain stable beta estimation
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(20).mean()

    # 2. Normalize by turnover to adjust for liquidity-driven price impact
    # Uses turnover ratio instead of absolute volume to avoid size bias
    # Adding small constant for numerical stability
    volatility = TS_STD(ret, 20)
    liquidity_adj_signal = momentum / (turnover + 1e-9) / (volatility + 1e-9)

    # 3. Apply a shorter 10-bar DECAYLINEAR to improve signal decay horizon
    # This balance aims to reduce turnover costs while keeping signal fresh
    smoothed_signal = DECAYLINEAR(liquidity_adj_signal, 10)

    # 4. Final ZSCORE to standardize cross-sectional impact
    return ZSCORE(smoothed_signal)