from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    close_prev = c.shift(1)
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Beta-neutralize returns to isolate stock-specific skill
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Calculate overnight gap as a signal of overnight mean-reversion potential
    gap = (o - close_prev) / close_prev

    # Use 50-period volatility to identify regime-stable anomalies
    vol = TS_STD(res_ret, 50)

    # Combine signal components into a continuous rankable score
    # We use ZSCORE to normalize cross-sectional differences
    raw_alpha = ZSCORE(gap) - ZSCORE(vol)

    # Apply EMA smoothing to reduce rank churn and improve turnover regularizer
    # EMA window is 20 bars to balance responsiveness and stability
    smoothed_alpha = EMA(raw_alpha, 20)

    # Return RANK to ensure cross-sectional ordering
    return RANK(smoothed_alpha)