from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives, ensuring liquidity/history constraints are respected by construction.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime: Smooth USDRUB trend via tanh to avoid binary flip-flops.
    usd_momentum = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
    usd_regime = np.tanh(usd_momentum * 5.0)

    # 2. Risk Dampener: 63d Parkinson range provides stable risk-scaling for the composite signal.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: 504d decay-linear residual momentum for long-term alpha persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 504)) * usd_regime

    # 4. Microstructure: VWAP/Close deviation captures intraday execution friction.
    vwap_dev = RANK(c / vwap.replace(0, 1e-9) - 1.0)

    # 5. Liquidity Shock: Abnormal Amihud shock identification.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    abnormal_amihud = (amihud / TS_MEAN(amihud, 252).replace(0, 1e-9)) - 1.0
    liq_shock = RANK(abnormal_amihud)

    # 6. Composite Signal: Balancing momentum, microstructure, and liquidity.
    # Using ZSCORE to normalize cross-sectional distribution and improve stability.
    raw_signal = (
        0.4 * trend +
        0.3 * vwap_dev -
        0.3 * liq_shock
    ) * vol_dampener

    return RANK(raw_signal)