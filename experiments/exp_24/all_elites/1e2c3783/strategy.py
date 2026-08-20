from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, TS_STD, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutralized idiosyncratic return for clean alpha signal
    beta = REGBETA(ret, mkt_ret, 63)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Overnight microstructure signal: capture gap behavior
    # Logic: extreme overnight gaps often mean-revert in liquid names
    gap = np.log(o / prev_c.replace(0, np.nan))
    gap_signal = -ZSCORE(gap.clip(-0.1, 0.1))

    # 3. Normalized liquidity-adjusted friction
    # Using rank-normalization to prevent volume scale from distorting the signal
    liquidity_friction = RANK(v.rolling(20).mean())
    
    # 4. Integrate return sign and volume-based confidence
    # Combine the residual return trend with the gap-reversal signal
    raw_signal = res_ret * liquidity_friction + 0.5 * gap_signal

    # 5. Adaptive volatility dampening to improve tail-risk consistency
    # Normalizing by rolling volatility prevents high-alpha, high-vol junk
    vol_damp = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # 6. Final smoothing using EMA to ensure signal persistence and lower turnover
    # 21-bar EMA balances recency with cost-efficient churn reduction
    final_signal = EMA(raw_signal * vol_damp, 21)

    return RANK(final_signal)