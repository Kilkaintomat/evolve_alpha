from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime trend.
    # Using 60-day EMA of log-delta to provide a fluid, less-binary regime bias than raw sign.
    usd_regime = EMA(DELTA(np.log(usdrub), 1), 60)

    # 2. Volatility Dampener: Parkinson range smoothed over 63 days (quarterly) for responsiveness.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum with decay-linear persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126))

    # 4. Liquidity & Concentration: Abnormal Amihud and Volume Intensity.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    abnormal_amihud = RANK((amihud / TS_MEAN(amihud, 252)) - 1.0)
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 5. Volatility-Adjusted Gap: Overnight return normalized by recent volatility.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))

    # 6. Composite Signal Construction: Dynamically weighted macro interaction.
    # Combine trend, gap, and liquidity with concentration and regime-conditioning.
    raw_signal = (
        0.45 * trend * SIGN(usd_regime) + 
        0.25 * gap_signal - 
        0.15 * abnormal_amihud + 
        0.15 * vol_conc
    ) * vol_dampener

    # Final cross-sectional ranking ensures stability and long-only book adherence.
    return RANK(raw_signal)