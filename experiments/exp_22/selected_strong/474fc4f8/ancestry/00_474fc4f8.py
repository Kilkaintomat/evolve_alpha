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
    dy = panel['div_yield'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed FX trend for regime adaptation
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0)

    # 2. Risk Control: Parkinson volatility term-structure to detect regime shifts
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_10 = EMA(park, 10)
    park_60 = EMA(park, 60)
    vol_dampener = 1.0 / (1.0 + (park_10 / (park_60 + 1e-9)))

    # 3. Residual Trend: 126d decay-linear residual momentum for persistent alpha
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)

    # 4. Dividend Seasonality: Yield relative to 252d rolling mean
    div_season = (dy / (TS_MEAN(dy, 252) + 1e-9)) - 1.0

    # 5. Microstructure: Volume-weighted price pressure (close/vwap deviation)
    vwap_pressure = (c - vwap) / vwap

    # 6. Liquidity: Volatility-adjusted Amihud shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 60)) / (TS_STD(amihud, 60) + 1e-9)

    # 7. Composite Construction: Blend signals with regime and seasonality tilts
    raw_signal = (0.4 * trend * usd_regime - 0.2 * liq_shock + 0.2 * vwap_pressure + 0.2 * div_season) * vol_dampener

    # 8. Non-linear activation: Smoothing via 45-period DECAYLINEAR to reduce churn
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 45), 1.2)

    return RANK(final_signal)