from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime.
    # Using 60-bar EMA on USDRUB delta to capture medium-term regime shifts without excessive turnover.
    usd_regime = EMA(DELTA(np.log(usdrub), 60), 60)

    # 2. Volatility Dampener: Parkinson range dampened with 63-bar (quarterly) lookback.
    # More responsive to recent volatility than 252-day variants.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum.
    # Using 252-day lookback for structural persistence, scaled by smoothed regime.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * SIGN(usd_regime)

    # 4. Abnormal Amihud: Idiosyncratic liquidity shocks.
    # Captures liquidity demand relative to local norms.
    amihud = (res_ret.abs() / v.replace(0, 1e-9))
    amihud_abnormal = (amihud / TS_MEAN(amihud, 252)) - 1.0
    liq_shock = RANK(amihud_abnormal)

    # 5. Volume Concentration: Institutional flow intensity.
    # Identifies intensity beyond typical turnover.
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 6. Gap Signal: Volatility-adjusted intraday jump.
    # Normalizing by 20-day volatility reduces sensitivity to low-vol noise.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(gap / (TS_STD(ret, 20) + 1e-9))

    # 7. Composite Construction: Combining trend, microstructure, and volume concentration.
    raw_signal = (
        0.40 * trend + 
        0.20 * gap_signal - 
        0.20 * liq_shock + 
        0.20 * vol_conc
    ) * vol_dampener

    # Return cross-sectional rank for long-only book.
    return RANK(raw_signal)