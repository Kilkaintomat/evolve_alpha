from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Scaled FX trend for regime sensitivity
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 63)
    usd_regime = np.tanh(usd_trend * 5.0) # Reduced scaling to preserve nuance

    # 2. Risk Control: Parkinson range volatility dampener, aligned with 63d window
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: 63d decay-linear residual momentum
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)

    # 4. Microstructure: VWAP pressure component
    vwap_pressure = (c / vwap.replace(0, 1e-6) - 1.0)

    # 5. Liquidity: Amihud liquidity shock, 63d window matching the momentum signal
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 63)) / (TS_STD(amihud, 63) + 1e-9)

    # 6. Composite Construction: Blend trend, microstructure pressure, and liquidity shock
    raw_signal = (0.5 * trend * usd_regime + 0.3 * vwap_pressure - 0.2 * liq_shock) * vol_dampener

    # 7. Non-linear activation: Reduced exponent 1.2 and smoothing 20 to improve responsiveness
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)

    return RANK(final_signal)