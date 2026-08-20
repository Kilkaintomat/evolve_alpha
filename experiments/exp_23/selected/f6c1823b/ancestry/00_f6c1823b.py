from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, DECAYLINEAR, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Idiosyncratic return: 60-day window to capture skill
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - (beta.shift(1) * mkt_ret)

    # 2. Corwin-Schultz spread proxy for liquidity friction
    # High values indicate deteriorating liquidity, penalizing the factor
    spread = np.log(h / l)**2
    liquidity_friction = DECAYLINEAR(spread, 20)

    # 3. Overnight Gap anomaly (Open/PrevClose)
    # Captures non-correlated overnight sentiment shifts
    gap = (o / c.shift(1)) - 1.0

    # 4. Synthesize alpha: Combine idiosyncratic signal with liquidity and gap
    # Reward low liquidity friction and positive overnight gaps
    raw_signal = (resid_ret / (turnover + 1e-6)) - (liquidity_friction * 0.5) + (gap * 0.3)

    # 5. Volatility adjustment and faster smoothing
    # 25-day smoothing targets more reactive signal turnover
    vol_adj = TS_STD(ret, 20)
    smoothed_signal = DECAYLINEAR(raw_signal / (vol_adj + 1e-6), 25)

    # 6. Final cross-sectional rank for robustness
    return RANK(smoothed_signal)