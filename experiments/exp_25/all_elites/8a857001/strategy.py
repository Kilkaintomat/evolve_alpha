from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_CORR, SHIFT, SIGNEDPOWER, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Standardized VWAP divergence
    # Used as a mean-reverting indicator of price-exhaustion
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Overnight Gap: Vol-adjusted for abnormal moves only
    # Dividing by std(20) normalizes the gap to focus on unexpected news
    raw_gap = (o / (c_prev + 1e-9)) - 1.0
    gap = raw_gap / (TS_STD(raw_gap, 20) + 1e-9)

    # 3. Macro-tilt: Correlation of returns to USDRUB
    # Captures exposure to currency-related regime shifts
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 4. Integrated Signal Construction
    # Interaction between microstructure pressure and macro trends
    ret_vol_corr = TS_CORR(ret, volume, 20)
    raw_signal = (intraday_pressure + gap) * ret_vol_corr + macro_tilt

    # 5. Non-linear compression to dampen extreme noise
    dispersed_signal = SIGNEDPOWER(raw_signal, 0.5)

    # 6. Persistence Enforcement: Increased to 120-day linear decay
    # Lower turnover is critical for fitness; long smoothing reduces churn
    smoothed_alpha = DECAYLINEAR(dispersed_signal, 120)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)