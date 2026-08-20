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

    # 2. Adaptive Multi-scale Residual Trend: Blend 15d and 20d momentum with 20d rolling beta
    beta = REGBETA(ret, mkt_ret, 20).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Gap Factor: Overnight vs Intraday performance
    gap = (o / c_prev - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal with regime tilt and gap integration
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock, 1.0)

    # 6. Parkinson Range Volatility Scaling for improved tail-risk management
    parkinson_vol = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_scaler = EMA(parkinson_vol, 20) + 1e-9
    final_signal = raw_signal / vol_scaler

    # 7. Final rank with adaptive 5d DECAYLINEAR smoothing for high-frequency alpha
    return RANK(DECAYLINEAR(final_signal, 5))