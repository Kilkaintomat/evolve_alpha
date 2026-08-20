from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Higher persistence with 20-day EMA to capture structural friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility: Parkinson-based regime dampener (rank-normalized)
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = RANK(EMA(park, 20) / (EMA(park, 120) + 1e-9))

    # 3. Residual Trend Component: Longer window to reduce churn
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Gap Component: Sentiment with relative volume weight
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 5. Dividend Yield: Anomaly to diversify from pure momentum style
    div_signal = RANK(div_yield)

    # 6. Macro Gate: Regulating exposure based on FX volatility trend
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_gate = 1.0 + np.sign(usd_delta) * 0.1

    # 7. Composite construction: Rank-ensemble to dampen sensitivity
    # Use rank-based ensemble to ensure consistent influence across regimes
    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal + 0.2 * div_signal - 0.2 * cs_spread) * (1.0 - 0.2 * vol_ratio) * macro_gate

    return RANK(raw_signal)