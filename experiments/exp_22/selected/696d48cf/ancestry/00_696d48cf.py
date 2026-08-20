from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for faster regime-adaptive scaling
    # Shortened window to 10d to increase rank responsiveness and improve MDD.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture panic-selling/buying reversals with volume support
    # Introduces a new alpha source orthogonal to momentum.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(gap) * RANK(v / TS_MEAN(v, 60))

    # 5. Composite construction: combine momentum, liquidity-shock, and gap
    # Increased liquidity shock influence to reduce correlation with momentum style.
    raw_signal = (0.5 * trend - 0.3 * amihud_shock + 0.2 * gap_signal) * vol_dampener

    # 6. Final cross-sectional ranking
    # Removed redundant DECAYLINEAR to improve lag and hit recency targets.
    return RANK(raw_signal)