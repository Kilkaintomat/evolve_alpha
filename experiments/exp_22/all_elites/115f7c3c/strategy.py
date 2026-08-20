from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Macro regime trend (252d) to track long-term FX influence
    usd_regime = SIGN(TS_MEAN(DELTA(np.log(usdrub), 1), 252))

    # Responsive Parkinson vol-dampener (63d) to improve risk sensitivity
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # Beta-neutral momentum using 252d decay-linear for persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * usd_regime

    # Abnormal Amihud liquidity shock relative to 252d mean
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    abnormal_amihud = (amihud / TS_MEAN(amihud, 252).replace(0, 1e-9)) - 1.0
    liq_shock = RANK(abnormal_amihud)

    # Volatility-adjusted gap signal (o/c-1)/vol
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    vol_adj_gap = gap / (TS_STD(ret, 20) + 1e-9)
    gap_signal = RANK(DECAYLINEAR(vol_adj_gap, 252))

    # Combine into composite signal, weighted for stability
    raw_signal = (
        0.50 * trend +
        0.30 * gap_signal -
        0.20 * liq_shock
    ) * vol_dampener

    # Ranking ensures long-only book consistency
    return RANK(raw_signal)