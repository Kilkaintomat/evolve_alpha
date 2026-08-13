from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro Regime: Smoothed USDRUB momentum
    usd_momentum = (usdrub - usdrub.shift(120)) / (usdrub.shift(120) + 1e-9)
    usd_regime = np.tanh(usd_momentum * 5.0)

    # 2. Risk Dampener: Increased EMA window (63d) to capture structural volatility regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: 504-day decay-linear provides long-term persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 504)) * usd_regime

    # 4. Liquidity: Rank-based liquidity to avoid linear outliers
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    abnormal_amihud = (amihud / TS_MEAN(amihud, 252).replace(0, 1e-9)) - 1.0
    liq_shock = RANK(abnormal_amihud)

    # 5. Gap Mean Reversion: 63d decay for short-term microstructure
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap / (TS_STD(ret, 20) + 1e-9), 63))

    # 6. Composite Signal: Weighted to penalize illiquidity while ensuring persistence
    raw_signal = (
        0.50 * trend +
        0.20 * gap_signal -
        0.30 * liq_shock
    ) * vol_dampener

    # Return cross-sectional ranking
    return RANK(raw_signal)