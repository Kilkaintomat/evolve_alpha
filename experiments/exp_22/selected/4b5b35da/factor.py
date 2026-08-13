from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Volatility Dampener: Lengthened to 126d to ensure regime stability and reduce MDD
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 126)) + 0.1)

    # 2. Residual Trend: Longer 252d DECAYLINEAR to improve autocorrelation and lower turnover
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)

    # 3. Non-linear Interaction: CORR(ret, volume) filters momentum quality
    # Only trends reinforced by volume (positive correlation) are strengthened
    vol_price_interact = CORR(ret, v, 20)
    trend_filtered = trend * (1.0 + vol_price_interact)

    # 4. Normalized Gap Signal: Scaled by lagged turnover to refine overnight alpha
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = DECAYLINEAR(gap / (v.shift(1) + 1e-6), 126)

    # 5. Liquidity Shock: Robust rank-based filter for Amihud-style distress
    amihud = (res_ret.abs() / v)
    liq_shock = RANK((amihud / TS_MEAN(amihud, 126).replace(0, 1e-6)) - 1.0)

    # 6. Composite construction: Balanced alpha with non-linear trend filter
    raw_signal = (0.5 * trend_filtered - 0.3 * liq_shock + 0.2 * gap_signal) * vol_dampener

    # Cross-sectional ranking remains the primary output for the long-only book
    return RANK(raw_signal)