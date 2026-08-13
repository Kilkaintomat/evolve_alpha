from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DELTA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Stable beta estimation using 252-day window
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Amihud illiquidity to capture institutional order flow
    # Using EMA to smooth institutional flow impact
    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    liq_factor = RANK(EMA(amihud, 60))

    # 3. Microstructure indicator: VWAP vs Close price pressure
    # Captures intraday mean-reversion friction; normalized for cross-sectional comparison
    price_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 4. Continuous Macro Regime Filter (USDRUB)
    # Reduced gain to 3.0 to decrease sensitivity to noise and reduce turnover
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = np.tanh(usd_delta * 3.0)

    # 5. Volatility-of-Volatility filter to dampen regime transitions
    # This protects against entries during unstable periods of high vol-of-vol
    vol_of_vol = TS_STD(TS_STD(res_ret, 20), 60)
    vov_filter = 1.0 / (1.0 + ZSCORE(vol_of_vol))

    # 6. Volatility-adjusted Trend Component
    # Scale by historical volatility to prioritize high-conviction momentum
    trend = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)

    # 7. Composite signal construction
    # Combining momentum, liquidity, and pressure, filtered by macro and vol-of-vol
    raw_alpha = usd_regime * vov_filter * (0.5 * RANK(trend) - 0.3 * liq_factor + 0.2 * price_pressure)

    # 8. Final ranking with increased smoothing
    # Using 30-day DECAYLINEAR to reduce signal churn and align with optimal autocorrelation
    return RANK(DECAYLINEAR(raw_alpha, 30))