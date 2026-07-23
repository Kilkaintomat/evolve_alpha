from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # Idiosyncratic return using 63-bar beta-neutralization (robust trend window).
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # Trend conviction: SLOPE_T / TS_STD (63-bar shift).
    # Measures consistency of residual price movement.
    trend_conv = SLOPE_T(resid_ret, 63) / (TS_STD(resid_ret, 63) + 1e-12)

    # Amihud liquidity filter: captures impact of trading cost on returns.
    # Using RANK to ensure stable cross-sectional impact.
    amihud = (ret.abs() / (val + 1e-12)).rolling(63).mean()
    liq_filter = RANK(amihud)

    # Relative volume trend: captures institutional participation.
    vol_trend = vol / (EMA(vol, 63) + 1e-12)

    # Combine features additively using RANK to balance component influence.
    # This prevents any single component from dominating the signal.
    raw_signal = RANK(resid_ret) + RANK(trend_conv) - liq_filter + RANK(vol_trend)

    # Smooth with 63-bar EMA to maintain responsiveness while meeting turnover constraints.
    # This reduces signal churn and improves the rank autocorrelation.
    smoothed_signal = EMA(raw_signal, 63)

    # Final cross-sectional ZSCORE to stabilize the ranking for book construction.
    return ZSCORE(smoothed_signal)