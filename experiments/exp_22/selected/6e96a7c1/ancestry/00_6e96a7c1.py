from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend using 60-bar window for responsiveness.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0)

    # 2. Risk Control: Parkinson volatility dampener with 20-bar spike filter.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Trend: Multi-scale momentum (63d and 252d) for stability and alpha.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)
    trend_slow = EMA(res_ret, 252) / (TS_STD(res_ret, 252) + 1e-9)
    trend = 0.6 * trend_fast + 0.4 * trend_slow

    # 4. Microstructure: Volume-weighted price pressure (close/vwap deviation).
    vwap_pressure = (c - vwap) / vwap

    # 5. Liquidity: Volatility-adjusted Amihud shock (shortened to 20d).
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 20)) / (TS_STD(amihud, 20) + 1e-9)

    # 6. Composite Construction: Blend signals with regime tilt and microstructure alpha.
    raw_signal = (0.5 * trend * usd_regime - 0.2 * liq_shock + 0.3 * vwap_pressure) * vol_dampener

    # 7. Non-linear activation: Smoothing via 20-bar WMA and SIGNEDPOWER to prevent churn.
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)

    return RANK(final_signal)