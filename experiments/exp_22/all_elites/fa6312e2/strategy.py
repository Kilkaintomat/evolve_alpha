from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Continuous Macro Regime: Smooth correlation between FX and market for regime adaptation
    fx_ret = DELTA(np.log(usdrub), 1)
    usd_regime = np.tanh(CORR(fx_ret, mkt_ret, 63) * 10.0)

    # 2. Responsive Parkinson vol-dampener (21d) to capture sudden vol-of-vol spikes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 21)) + 1.0)

    # 3. Beta-neutral momentum using 504d decay-linear for long-term persistence
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 504)) * usd_regime

    # 4. Intraday price pressure indicator
    pressure = (c - o) / (h - l + 1e-9)
    pressure_signal = RANK(EMA(pressure, 20))

    # 5. Liquidity shock using 252d mean-reversion
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    liq_shock = RANK((amihud / TS_MEAN(amihud, 252).replace(0, 1e-9)) - 1.0)

    # 6. Volatility-adjusted gap signal (63d decay for localized exhaustion)
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    vol_adj_gap = gap / (TS_STD(ret, 20) + 1e-9)
    gap_signal = RANK(DECAYLINEAR(vol_adj_gap, 63))

    # 7. Composite factor with increased weight on liquidity and intraday pressure
    raw_signal = (
        0.30 * trend +
        0.20 * gap_signal +
        0.20 * pressure_signal -
        0.30 * liq_shock
    ) * vol_dampener

    # Ranking ensures long-only book consistency per cross-section
    return RANK(raw_signal)