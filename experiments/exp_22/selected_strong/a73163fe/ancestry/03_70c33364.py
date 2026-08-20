from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adjusted prices for momentum and volume for liquidity filtering
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Macro-Regime Trigger: 120-day USDRUB trend as a smooth multiplier
    # Using tanh creates a continuous transition rather than a binary flip to reduce signal churn
    usd_trend = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
    macro_regime = np.tanh(usd_trend * 10)

    # 2. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using 120-day EMA to smooth out high-frequency noise and capture persistent costs
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 3. Beta-neutralized trend component with 120-day window
    # Longer window reduces churn and captures persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Liquidity-weighted gap component with increased smoothing
    # Using 120-day EMA to minimize turnover
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 5. Composite construction: combine signals with smooth macro adaptation
    # Penalize high cs_spread as a liquidity-risk cost
    raw_signal = (0.5 * trend_signal * macro_regime + 0.3 * gap_signal - 0.2 * cs_spread)

    # 6. Final ranking for cross-sectional stability
    # RANK ensures signal range is bounded across the cross-section
    return RANK(raw_signal)