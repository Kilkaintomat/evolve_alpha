from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Improved liquidity friction
    # Amihud liquidity measure: price impact per unit of volume
    amihud = RANK(abs(ret) / (vol.replace(0, 1e-9) + 1e-9))
    cs_spread = RANK(EMA((np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0)), 10))
    micro_signal = 0.6 * amihud + 0.4 * cs_spread

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Using slope instead of level to capture velocity
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # SLOPE_T captures the persistence of the residual trend
    trend_signal = RANK(SLOPE_T(res_ret, 40))

    # 4. Overnight component
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Lottery-Effect Penalty: Expanded window to 40 days for sustained effects
    lottery_penalty = RANK(TS_MAX(ret, 40))

    # 6. Composite construction
    raw_signal = (0.35 * trend_signal + 0.25 * gap_signal - 0.2 * micro_signal - 0.2 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: DECAYLINEAR(40) to preserve signal over the information horizon while curbing turnover
    return RANK(DECAYLINEAR(raw_signal, 40))