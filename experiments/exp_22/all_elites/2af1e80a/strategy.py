from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 126d window
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Multi-scale Residual Trend: Blend 15d and 63d momentum
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Gap Factor: Overnight vs Intraday performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal with regime tilt and gap integration
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock, 1.2)

    # 6. Volatility-based scaling to dampen noise
    signal_vol = TS_STD(raw_signal, 20)
    final_signal = raw_signal / (signal_vol + 1e-9)

    # 7. Final rank with adaptive 15d EMA smoothing
    return RANK(EMA(final_signal, 15))