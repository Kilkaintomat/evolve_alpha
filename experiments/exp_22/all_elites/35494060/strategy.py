from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Multi-scale Residual Trend: Capture 15d and 63d beta-neutral momentum
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 2. Enhanced Gap Factor: Non-linear transform of overnight performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)
    gap_signal = SIGNEDPOWER(gap, 1.5)

    # 3. Microstructure: Amihud liquidity shock using a 126d baseline
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 4. Composite signal combining trend, gap, and microstructure factors
    raw_signal = (trend_signal + 0.5 * gap_signal - 0.4 * liq_shock)

    # 5. Volatility Scaling: Use Parkinson Range (60d) for dynamic risk adjustment
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    signal_vol = EMA(park, 60).pow(0.5)
    scaled_signal = raw_signal / (signal_vol + 1e-9)

    # 6. Final rank with DECAYLINEAR smoothing to reduce churn and maintain persistence
    return RANK(DECAYLINEAR(scaled_signal, 20))