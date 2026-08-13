from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 126d window
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Adaptive Multi-scale Residual Trend: Shortened beta window to 40d for responsiveness
    beta = REGBETA(ret, mkt_ret, 40).shift(1)
    res_ret = ret - beta * mkt_ret
    # Blend 15d and 40d momentum for trend persistence
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Microstructure Gap Factor: Overnight vs Intraday performance
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = (overnight - intraday) / (TS_STD(ret, 20) + 1e-9)

    # 4. Liquidity: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Volatility-based normalization using Parkinson range to capture intraday noise
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = EMA(parkinson, 20) + 1e-9

    # 6. Composite signal with regime tilt and gap integration
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.4 * gap_anomaly - 0.3 * liq_shock, 1.0)
    final_signal = raw_signal / vol_scaler

    # 7. Final rank with reduced 15d smoothing to improve signal reactivity
    return RANK(EMA(final_signal, 15))