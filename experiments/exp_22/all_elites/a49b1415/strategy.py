from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional alignment
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Continuous Macro-Regime Indicator
    # Use tanh to map trends to a continuous [-1, 1] range, avoiding binary sign() noise
    usd_trend = np.tanh(usdrub.diff(126) / (usdrub.rolling(126).std() + 1e-9))
    oil_trend = np.tanh(brent.diff(126) / (brent.rolling(126).std() + 1e-9))
    macro_regime = (usd_trend + oil_trend) / 2.0

    # 2. Volatility-Adjusted Residual Momentum
    # Use a trailing Sharpe-like ratio to ensure trend signals favor path quality/consistency
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_sharpe = EMA(res_ret, 126) / (TS_STD(res_ret, 126) + 1e-9)
    trend_signal = RANK(trend_sharpe) * macro_regime

    # 3. Parkinson persistence dampener
    # Use tanh on the log-vol ratio to soften dampening transitions
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = np.tanh(EMA(park, 60) / (EMA(park, 252) + 1e-9))

    # 4. Liquidity-weighted Volume Trend
    # Capture accumulation flow pressure relative to long-term baseline
    vol_trend = RANK(vol / TS_MEAN(vol, 126).replace(0, 1e-9))

    # 5. Composite construction: combine momentum with volume and vol-regime dampener
    # Weights balanced to emphasize persistent momentum and volume flow
    raw_signal = (0.7 * trend_signal + 0.3 * vol_trend) / (1.0 + vol_dampener)

    # 6. Final ranking: ensure robust cross-sectional distribution
    return RANK(raw_signal)