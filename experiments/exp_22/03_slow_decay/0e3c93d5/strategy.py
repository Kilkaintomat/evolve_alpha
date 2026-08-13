from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: USDRUB trend to modulate regime sensitivity using 252-day window.
    usd_regime = SIGN(TS_MEAN(DELTA(np.log(usdrub), 1), 252))

    # 2. Volatility Dampener: Parkinson range smoothed over 252 days.
    # Uses log1p to suppress extreme volatility outliers.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 252)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback for long-term persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * usd_regime

    # 4. Amihud Liquidity Shock: Idiosyncratic price impact per unit of volume.
    # Using volatility-weighted mean to adapt to market conditions.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    liq_shock = RANK(amihud - TS_MEAN(amihud, 252))

    # 5. Gap Component: Overnight signal reduced in weight to minimize noise.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 252))

    # 6. Composite Signal: Non-linear interaction between liquidity and volatility.
    # Ensures liquidity penalties are magnified in high-volatility regimes.
    raw_signal = (
        0.60 * trend + 
        0.15 * gap_signal - 
        0.25 * (liq_shock * (1.0 - vol_dampener))
    ) * vol_dampener

    # 7. Final cross-sectional ranking.
    return RANK(raw_signal)