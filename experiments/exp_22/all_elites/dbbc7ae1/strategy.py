from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Tanh trend on FX
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 5.0) # Reduced multiplier to prevent binary regime flipping

    # 2. Microstructure: Price pressure relative to VWAP
    vwap_diff = (c - vwap) / c.replace(0, 1e-9)

    # 3. Risk Control: Parkinson range volatility dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)

    # 4. Residual Trend: 63d decay-linear residual momentum
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)

    # 5. Liquidity: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 6. Composite Construction: Combining microstructure, momentum, and liquidity
    # Using vwap_diff to capture short-term microstructure inefficiency
    raw_signal = (0.5 * trend * usd_regime - 0.2 * liq_shock - 0.3 * RANK(vwap_diff)) * vol_dampener

    # 7. Smoothing: Reduced decay to 20 bars to improve responsiveness while keeping turnover managed
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.2)

    return RANK(final_signal)