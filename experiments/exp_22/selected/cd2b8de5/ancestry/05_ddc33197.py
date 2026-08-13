from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Parkinson range regime dampener
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Residual Trend Component: Beta-neutralized momentum (120-day smoothing)
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # 120-day trend provides better signal-to-noise ratio than the previous 60-day window
    trend_signal = RANK(EMA(res_ret, 120) / (TS_STD(res_ret, 120) + 1e-9))

    # 4. Exhaustion component: Distance to yearly high to capture mean-reversion risk
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 5. Overnight component: Gap signal with relative volume filter
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60))

    # 6. Style Diversification: Incorporate dividend yield to reduce momentum crowding
    yield_signal = RANK(div_yield)

    # 7. Composite construction: Rank-ensemble approach to dampen sensitivity and turnover
    # Each component is ranked cross-sectionally to ensure equal impact, minimizing noise amplification
    raw_signal = (0.3 * trend_signal + 0.2 * gap_signal - 0.2 * cs_spread - 0.15 * dist_to_high + 0.15 * yield_signal) * vol_dampener

    # Final ranking for cross-sectional factor
    return RANK(raw_signal)