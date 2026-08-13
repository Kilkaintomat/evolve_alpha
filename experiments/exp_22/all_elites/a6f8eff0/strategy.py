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

    # 1. Macro-Conditioning: USDRUB trend to capture currency-induced regime shifts.
    # Using 252-day trend to align with longer signal horizon.
    usd_regime = SIGN(TS_MEAN(DELTA(np.log(usdrub), 1), 252))

    # 2. Volatility Dampener: Parkinson range smoothed over 63 days (quarterly) for responsiveness.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 63)) + 1.0)

    # 3. Residual Trend: Beta-neutral momentum using 252-day lookback for long-term persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 252) + 1e-9), 252)) * usd_regime

    # 4. Institutional Volume Concentration: Captures abnormal flow intensity.
    vol_conc = RANK(v / TS_MEAN(v, 20))

    # 5. Volatility-Adjusted Gap: Overnight return normalized by recent volatility.
    gap = (o / c.shift(1).replace(0, 1e-9)) - 1.0
    gap_signal = RANK(DECAYLINEAR(gap / (TS_STD(ret, 20) + 1e-9), 252))

    # 6. Composite Signal Construction: Weights prioritized by structural stability.
    # vol_dampener ensures risk-adjusted exposure across the cross-section.
    raw_signal = (
        0.50 * trend + 
        0.30 * gap_signal + 
        0.20 * vol_conc
    ) * vol_dampener

    # 7. Final cross-sectional ranking ensures stability of the long-only long-short book.
    return RANK(raw_signal)