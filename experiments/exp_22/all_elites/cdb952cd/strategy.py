from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Continuous Macro Regime: Tanh-mapped USDRUB delta
    # Smoothed trend to avoid binary jumps, captured over 60 days
    usd_delta = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_delta * 10.0)

    # 2. Adaptive Risk Control: 20-day Parkinson Volatility dampener
    # Shortened window to 20 days for faster response to volatility spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 20)) + 1.0)

    # 3. Residual Momentum: Shortened 40-day window for faster decay
    # Using ZSCORE for better cross-sectional balance of alpha contributors
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = ZSCORE(EMA(res_ret, 40))

    # 4. Liquidity-Pressure: VWAP-based deviation component
    # Captures intraday mean-reversion pressure
    vwap = panel['vwap'].unstack('secid')
    price_pressure = ZSCORE(c / vwap - 1.0)

    # 5. Composite signal construction
    # Balancing trend and microstructure with continuous regime scaling
    raw_signal = (0.7 * trend + 0.3 * price_pressure) * usd_regime * vol_dampener

    # 6. Final Ranking: 10-day decay to optimize turnover and alpha persistence
    # Shorter decay window reduces signal autocorrelation and improves responsiveness
    return RANK(DECAYLINEAR(raw_signal, 10))