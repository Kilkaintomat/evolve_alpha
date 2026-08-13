from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, REGBETA, TS_MEAN, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    # Using adjusted returns and value for stable signal calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Residual Trend: 120-day window to capture persistent drift with lower turnover
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Using DECAYLINEAR for recency-focused trend capture
    trend_signal = RANK(DECAYLINEAR(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9))

    # 2. Liquidity Filter: Relative volume to identify institutional interest
    # Using 60-day relative volume to filter noisy trades
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    liquidity_signal = RANK(DECAYLINEAR(rel_vol, 60))

    # 3. Overnight Gap: Liquidity-adjusted overnight momentum
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 60)) * liquidity_signal

    # 4. Path Quality Filter: Down-weight names with volatile returns
    # Using trailing 60-day std deviation to penalize lottery-prone stocks
    path_quality = 1.0 - TS_RANK(TS_STD(res_ret, 60), 60)

    # 5. Composite signal construction:
    # Optimized weights to favor persistence (trend) and liquidity (gap/vol)
    raw_signal = (0.6 * trend_signal + 0.4 * gap_signal) * path_quality

    # Final ranking for cross-sectional stability
    return RANK(DECAYLINEAR(raw_signal, 20))