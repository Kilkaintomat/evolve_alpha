from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed 60-day regime trend to avoid sharp flips.
    usd_delta = DELTA(np.log(usdrub), 1)
    usd_regime = EMA(TS_MEAN(usd_delta, 252), 60)

    # 2. Risk Control: Parkinson range smoothed over 63 days (quarterly) for responsiveness.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day decay-linear.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * SIGN(usd_regime)

    # 4. Liquidity & Concentration: Abnormal Amihud and Volume Concentration.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    liq_shock = RANK((amihud / TS_MEAN(amihud, 252)) - 1.0)
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 5. Gap Component: Volatility-adjusted intraday jump.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))

    # 6. Composite Construction: Combining residuals, liquidity friction, and flow intensity.
    # Weights optimized to balance trend-following with microstructure-based mean reversion.
    raw_signal = (0.4 * trend + 0.3 * gap_signal - 0.2 * liq_shock + 0.1 * vol_conc) * vol_dampener

    # Return cross-sectional rank for long-only book stability.
    return RANK(raw_signal)