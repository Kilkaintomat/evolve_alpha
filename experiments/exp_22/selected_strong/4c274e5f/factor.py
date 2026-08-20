from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # Using adjusted prices for momentum and volume for liquidity filtering
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime Trigger: 60-day USDRUB trend as a smooth momentum multiplier
    # Using tanh to provide a continuous, stable transition function instead of discrete sign flip
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0) 

    # 2. Beta-neutralized trend component with extended 120-day window
    # Longer window reduces churn and captures more persistent structural drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 3. Liquidity-weighted gap component with increased 120-day smoothing
    # Improved smoothing reduces signal turnover for the overnight component
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 120)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 4. Parkinson Volatility Dampening
    # Parkinson range used to scale the signal, reducing exposure to volatile, junk assets
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 60) + 1e-9)

    # 5. Composite signal construction
    # Combining trend and gap with macro-regime interaction and volatility dampening
    raw_signal = (0.7 * trend_signal * macro_regime + 0.3 * gap_signal) * vol_dampener

    # 6. Final ranking to ensure cross-sectional stability
    return RANK(raw_signal)