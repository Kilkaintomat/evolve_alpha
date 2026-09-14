from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required series
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Asymmetric windows to capture distinct alpha regimes
    rev_win = 10
    stoch_win = 60

    # Short-term mean reversion component
    mean_rev = (c - TS_MEAN(c, rev_win)) / (TS_STD(c, rev_win) + 1e-12)

    # Stochastic channel position for trend identification
    stoch = (c - TS_MIN(l, stoch_win)) / (TS_MAX(h, stoch_win) - TS_MIN(l, stoch_win) + 1e-12)

    # Rank-based fusion to normalize components and mitigate outlier impact
    raw_combined = RANK(mean_rev) + RANK(stoch)

    # Neutralize systematic market risk using a 50-bar window for stable beta
    beta = REGBETA(raw_combined, mkt, 50)
    resid = raw_combined - beta.shift(1) * mkt

    # Standardize cross-sectionally to enforce distribution and improve RankIC
    return ZSCORE(resid)