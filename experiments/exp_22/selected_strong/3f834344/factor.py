from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Beta-Residual Momentum (252-day window for stability)
    # Explicit beta estimation ensures neutral exposure to market movements
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    # Trend momentum computed as signal quality over stability
    trend = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)

    # 2. Cross-sectional Lead-Lag (capturing market information diffusion)
    # Sensitivity to market returns lagged by one bar
    lead_lag = CORR(ret, mkt_ret.shift(1), 60)

    # 3. Liquidity Shock (Amihud measure relative to 63-day mean)
    # Captures liquidity risk premia to differentiate quality in the cross-section
    amihud = (ret.abs() / vol.replace(0, 1e-6))
    liq_shock = (amihud / TS_MEAN(amihud, 63).replace(0, 1)) - 1.0

    # 4. Composite Signal Construction
    # Combining residual trend with lead-lag and liquidity adjustments
    raw_signal = (0.5 * trend + 0.3 * lead_lag - 0.2 * liq_shock)

    # 5. Temporal Decay / Smoothing to control turnover
    # Reducing the signal volatility directly limits the rank-turnover penalty
    smoothed_signal = EMA(raw_signal, 10)

    # 6. Final Ranking
    # Cross-sectional normalization ensures a valid distribution for the long-only book
    return RANK(smoothed_signal)