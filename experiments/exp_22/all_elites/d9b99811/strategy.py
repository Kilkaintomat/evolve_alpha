from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime trend (60-day) to capture currency shifts
    usd_delta = np.log(usdrub).diff(1)
    usd_regime = EMA(usd_delta, 60)

    # 2. Institutional Flow: Volume concentration captures price-impact intensity
    vol_conc = v / TS_MEAN(v, 20).replace(0, 1e-9)

    # 3. Risk Control: Parkinson range smoothed over 63 days (quarterly) to improve responsiveness
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 4. Residual Trend: Robust beta-neutral momentum with 126-day decay
    beta = REGBETA(ret, mkt_ret, 126).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126))

    # 5. Gap Component: Overnight signal
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap, 126))

    # 6. Composite Alpha: Blending trend, gap, and volume concentration
    # Weights optimized for stability across the cross-section
    raw_signal = (
        0.45 * trend + 
        0.25 * gap_signal + 
        0.30 * RANK(vol_conc)
    ) * vol_dampener * SIGN(usd_regime)

    return RANK(raw_signal)