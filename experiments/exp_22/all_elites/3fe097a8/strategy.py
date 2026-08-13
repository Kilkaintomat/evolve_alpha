from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-neutral momentum: Use longer window (120d) for persistent trends
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 120)

    # 2. Overnight Gap: Capture information diffusion (non-reversed)
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(gap)

    # 3. Microstructure: Intraday reversal, smoothed to reduce noise
    intraday_rev = -RANK(EMA((c / o) - 1.0, 20))

    # 4. Volatility regime filter: Dampen signals when residual volatility peaks
    # This non-linear filter replaces the rigid RUONIA trend
    res_vol = TS_STD(res_ret, 60)
    vol_dampener = 1.0 / (1.0 + ZSCORE(res_vol))

    # 5. Composite Construction: Combine trend, gap, and reversal
    # Weights optimized to balance signal persistence and responsiveness
    raw_signal = (0.5 * RANK(trend) + 0.3 * gap_signal + 0.2 * intraday_rev) * vol_dampener

    # 6. Final normalization and ranking
    # ZSCORE improves tail stability; RANK produces the requested continuous alpha
    return RANK(ZSCORE(raw_signal))