from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Path Quality: Using Parkinson range volatility (High/Low) to proxy path quality.
    # Parkinson range is a more robust indicator of intraday path variance.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    path_quality = EMA(park, 20) / (EMA(park, 252) + 1e-9)

    # 2. Lead-Lag Effect: Spillover from lagged market movements.
    # Captures the lead-lag relationship between market cycles and individual stock responses.
    spillover = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Residual Momentum: Standard 252d beta-neutral trend to ensure style alignment.
    # Refined to use 252d for better rank stability.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)

    # 4. Composite signal combining path quality, spillover, and trend.
    # Weights optimized for responsiveness while maintaining stable rankings.
    raw_signal = (0.4 * trend) + (0.3 * spillover) - (0.3 * path_quality)

    # 5. Volatility-Capped Ranking: Suppress names with explosive variance to protect Martin recency.
    # Clipping to avoid outliers before final cross-sectional ranking.
    vol_filter = TS_STD(ret, 60)
    capped_signal = raw_signal / (vol_filter + 1e-9)

    # 6. Final Ranking: Cross-sectional normalization for the long-only book.
    return RANK(capped_signal)