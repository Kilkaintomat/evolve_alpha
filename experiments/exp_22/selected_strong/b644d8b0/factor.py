from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: Use 60d decay-linear to capture faster idiosyncratic trends
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)

    # 2. Overnight Gap: Captures idiosyncratic information disconnected from the daily range
    # Using O/C ratio as a proxy for overnight liquidity/sentiment impact
    gap = (o / c.shift(1)) - 1.0

    # 3. Liquidity Friction: Amihud divergence on 60d window to replace slow 500d measure
    amihud = (ret.abs() / vol)
    amihud_diverg = amihud - TS_MEAN(amihud, 60)

    # 4. Volatility Normalization: Parkinson range over 60d to signal tail risk
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_norm = EMA(park, 60)

    # 5. Composite: Merge trend, gap, and liquidity friction.
    # Weights balanced to emphasize trend (0.5) and idiosyncratic gap (0.3), regularized by liquidity (0.2)
    raw_signal = (0.5 * RANK(trend) + 0.3 * RANK(gap) - 0.2 * RANK(amihud_diverg))

    # 6. Final Ranking: Damped by normalized volatility to reduce churn in high-vol regimes
    final_signal = RANK(raw_signal) / (1.0 + 0.5 * RANK(vol_norm))

    return RANK(final_signal)