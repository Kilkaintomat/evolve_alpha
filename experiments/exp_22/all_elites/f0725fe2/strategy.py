from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    # Using adjusted prices for consistency in trend estimation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 60))

    # 2. Dynamic Volatility: Parkinson range persistence
    # Using 120/250 windows to capture slow-moving regime shifts
    park = (np.log(h / l.replace(0, 1e-9) + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 60) / (EMA(park, 250) + 1e-9)
    vol_dampener = ZSCORE(1.0 / (vol_term + 1e-9))

    # 3. Trend Component: Longer-window beta-neutral momentum
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(EMA(res_ret, 120))

    # 4. Overnight Component: Gap persistence with relative volume filter
    # Captured via volume-weighted open/close gap anomaly
    gap = (o / c_prev) - 1.0
    gap_signal = RANK(EMA(gap, 60)) * RANK(vol / TS_MEAN(vol, 120).replace(0, 1e-9))

    # 5. Composite Signal: Balancing momentum and microstructure factors
    # ZSCORE ensures each component is normalized before aggregation
    raw_signal = 0.5 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal) - 0.2 * cs_spread
    
    # 6. Apply vol_dampener last to scale the composite signal
    final_signal = raw_signal * vol_dampener

    # 7. Final ranking provides the cross-sectional factor
    return RANK(final_signal)