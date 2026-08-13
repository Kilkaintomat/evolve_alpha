from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Volume-conditioned overnight gap signal
    # Use rank-based volume scaling to maintain liquidity-weighted response
    rel_vol = vol / TS_MEAN(vol, 60)
    gap = (o - c_prev) / c_prev.replace(0.0, np.nan)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 2. Faster responsive asymmetric tail-risk scaler
    # Using 20-day EMA for faster response to volatility shocks compared to 60-day mean
    neg_move = np.log(l / c_prev).clip(upper=0)
    down_vol = (neg_move.pow(2)) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (EMA(down_vol, 20).replace(0.0, np.nan).pow(0.5) + 1e-9)

    # 3. Market-residual momentum (lead-lag proxy)
    # Replacing fixed 252-day EMA with residualized return momentum to lower style correlation
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    res_mom = EMA(res_ret, 60)
    
    # 4. Composite construction
    # Combine gap signal and trend, weighted by the responsive vol scaler
    # Using rank-additive approach to keep cross-sectional structure
    raw_signal = (gap_signal + RANK(res_mom)) * vol_scaler

    # 5. Smoothing for turnover reduction
    # 60-bar decay to keep signal turnover within limits while improving recency
    return DECAYLINEAR(raw_signal, 60)