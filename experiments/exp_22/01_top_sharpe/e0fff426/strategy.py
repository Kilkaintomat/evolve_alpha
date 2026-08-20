from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DELTA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral residual return with adaptive 60d estimation to catch regime shifts
    beta = REGBETA(ret, mkt, 60).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Microstructure friction: Parkinson range vol / VWAP deviation
    # Parkinson range captures intraday volatility better than simple price diffs
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    pressure = (vwap - c) / (c + 1e-9)
    vol_scaling = (park / (park.rolling(20).mean() + 1e-9))
    friction = pressure * vol_scaling
    
    # 3. Macro Regime Filter (USDRUB) using sigmoid mapping for continuity
    usd_delta = TS_MEAN(DELTA(np.log(usdrub), 1), 60)
    macro_weight = 1.0 / (1.0 + np.exp(-10.0 * usd_delta))

    # 4. Momentum Component: 40-day trend of residual returns
    trend = EMA(res_ret, 40)

    # 5. Composite signal: Combine momentum and volatility-adjusted friction
    raw_alpha = macro_weight * (0.6 * trend + 0.4 * friction)

    # 6. Final Ranking: Use 15d DECAYLINEAR to improve stability and reduce turnover
    # This balances responsiveness with the need for lower churn to maximize net fitness
    return RANK(DECAYLINEAR(raw_alpha, 15))