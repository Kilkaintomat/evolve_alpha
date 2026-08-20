from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER, WMA_CN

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

    # 1. Macro-Conditioning: FX trend using 60-bar window.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 3.0) # Adjusted slope for stability

    # 2. Risk Control: Parkinson volatility dampener with 60-bar window for better regime capture.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 60)) + 1.0)

    # 3. Residual Trend: Multi-scale momentum with adaptive weightings.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    
    # Adaptive weights based on consistency of signal sign
    fast_t = res_ret / (TS_STD(res_ret, 63) + 1e-9)
    slow_t = res_ret.rolling(252).mean() / (TS_STD(res_ret, 252) + 1e-9)
    
    # weight based on correlation of trends; if divergent, rely on slow trend
    trend_consistency = ((fast_t.rolling(20).mean() * slow_t.rolling(20).mean()) > 0).astype(float)
    trend = (trend_consistency * 0.7 * fast_t + (1 - trend_consistency) * 0.3 * slow_t)

    # 4. Microstructure: Volume-weighted price pressure.
    vwap_pressure = (c - vwap) / vwap

    # 5. Liquidity: Volatility-adjusted Amihud shock.
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 63)) / (TS_STD(amihud, 63) + 1e-9)

    # 6. Composite Construction: Blend signals with regime tilt and microstructure alpha.
    raw_signal = (0.4 * trend * usd_regime - 0.2 * liq_shock + 0.4 * vwap_pressure) * vol_dampener

    # 7. Non-linear activation: Smoothing via 40-bar WMA to reduce turnover compared to decaylinear(20).
    final_signal = SIGNEDPOWER(WMA_CN(raw_signal, 40), 1.05)

    return RANK(final_signal)