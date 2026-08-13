from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SLOPE_T, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using volume and close for price-volume interaction mechanism
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Volume-weighted trend slope over 60 days (longer window reduces turnover)
    # Volume-weighting captures conviction behind the price trend
    vw_trend = SLOPE_T(c, 60) * (v / TS_MEAN(v, 60))

    # 2. Macro-Regime Filter: USDRUB trend relative to its mean
    # This helps flip or dampen signals based on currency-macro environment
    usd_ema_fast = EMA(usdrub, 30)
    usd_ema_slow = EMA(usdrub, 120)
    regime_filter = np.tanh(2.0 * (usd_ema_fast - usd_ema_slow))

    # 3. Market-Residualization: Subtract market beta to isolate idiosyncratic alpha
    # Using a 60-day REGBETA (via rolling slope proxying)
    mkt_beta = SLOPE_T(c, 60) / (SLOPE_T(mkt_ret.cumsum(), 60) + 1e-9)
    alpha = vw_trend - (mkt_beta * mkt_ret)

    # 4. Apply regime filter to residualized alpha
    final_signal = alpha * regime_filter

    # 5. Smoothing: 30-day DECAYLINEAR window balances decay_horizon and turnover
    smoothed_alpha = DECAYLINEAR(final_signal, 30)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_alpha)