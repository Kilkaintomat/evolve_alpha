from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price/volume data
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Decay-weighted Beta Neutralization: prioritize recent correlation
    # Using decay-weighted window allows responsiveness to regime shifts
    beta = REGBETA(ret, mkt_ret, 20)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Corwin-Schultz Liquidity Spread Estimate
    # Captures microstructure friction to normalize return expectations
    h_l_ratio = np.log((h / l.clip(lower=1e-9)) + 1e-9)
    spread = h_l_ratio.rolling(5).mean()
    spread_inv = 1.0 / (spread + 1e-9)
    
    # 3. Dynamic Alpha Synthesis
    # Combining residual returns with inverse spread to isolate quality momentum
    alpha = res_ret * ZSCORE(spread_inv)

    # 4. Multi-Decay Smoothing to balance churn and responsiveness
    # EMA(63) provides stable trend, EMA(21) provides fast microstructure alpha
    sig_slow = EMA(alpha, 63)
    sig_fast = EMA(alpha, 21)
    smoothed_trend = 0.7 * sig_slow + 0.3 * sig_fast

    # Return the cross-sectional ranking
    # Rank ensures neutral exposure to the market level while capturing relative performance
    return RANK(smoothed_trend)