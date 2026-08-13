from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Using adjusted prices for momentum and volume for liquidity filtering
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Macro-Regime Trigger: 60-day USDRUB trend as a momentum multiplier
    # This conditions the trend signal on the macro environment
    usd_trend = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = usd_trend.apply(lambda x: np.sign(x))

    # 2. Beta-neutralized trend component with extended window (120)
    # Longer window reduces churn and captures persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Normalize trend by volatility for scale-consistency
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 60) + 1e-9))

    # 3. Liquidity-weighted gap component with increased smoothing
    # Using normalized volume (rank) avoids sensitivity to outliers
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 4. Composite construction: combine signals with macro-regime interaction
    # Multiply macro_regime to flip signal sign based on FX trend
    raw_signal = (0.7 * trend_signal * macro_regime + 0.3 * gap_signal)

    # 5. Final ranking with stability-focused decay via RANK
    # This maintains cross-sectional coverage while reducing volatility
    return RANK(raw_signal)