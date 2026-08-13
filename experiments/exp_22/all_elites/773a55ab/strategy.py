from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorised processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral residual return with adaptive 60d estimation to catch regime shifts
    beta = REGBETA(ret, mkt, 60).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Intraday friction: VWAP-Close pressure weighted by relative liquidity
    pressure = (vwap - c) / (c + 1e-9)
    rel_vol = (val / TS_MEAN(val, 60)).replace(0, 1)
    friction = pressure * rel_vol
    
    # 3. Continuous Macro Regime Filter (USDRUB) using sigmoid mapping
    # Smooths the trend factor instead of binary multiplier to reduce signal churn
    usd_delta = TS_MEAN(DELTA(np.log(usdrub), 1), 60)
    macro_weight = 1.0 / (1.0 + np.exp(-10.0 * usd_delta))

    # 4. Momentum Component: 40-day trend of residual returns
    trend = EMA(res_ret, 40)

    # 5. Composite signal: Combine momentum, friction and regime filter
    # Friction is used to capture institutional microstructure signals
    raw_alpha = macro_weight * (0.6 * trend + 0.4 * friction)

    # 6. Final Ranking: Use shorter 5d EMA to improve responsiveness
    # Shorter smoothing window reduces decay horizon and improves ICIR
    return RANK(EMA(raw_alpha, 5))