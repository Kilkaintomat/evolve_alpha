from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    daily_ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
    park = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-1)

    # 3. Residual Trend Component: Normalized by rolling volatility
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Macro-conditional tilt: captures regime changes in FX
    usd_trend = (usdrub - usdrub.shift(40)) / (usdrub.shift(40) + 1e-9)
    macro_tilt = RANK(EMA(usd_trend, 20))

    # 5. Lottery Effect Penalty: Intensified penalty on high-frequency max returns
    lottery_penalty = RANK(TS_MAX(daily_ret, 5))

    # 6. Non-linear Volatility-Volume interaction
    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / (TS_MEAN(vol, 60) + 1e-9)))

    # 7. Composite construction: integrate macro-tilt and strengthened lottery penalty
    # Weights adjusted to favor macro-consistency and speculative junk filtering
    raw_signal = (0.25 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.4 * lottery_penalty + 0.15 * macro_tilt) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced EMA window to 5 days to increase responsiveness and lower autocorrelation
    return RANK(EMA(raw_signal, 5))