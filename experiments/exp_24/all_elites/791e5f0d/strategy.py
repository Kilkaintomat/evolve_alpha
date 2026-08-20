from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack variables to wide (begin x secid) for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 250 bars
    # This removes market exposure to isolate stock-specific price persistence
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)

    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
    # Captures intraday liquidity imbalance pressure (close-vwap divergence)
    v_pressure = (c - vwap) / (c + 1e-9)

    # 3. Macro Regime Filter: FX volatility dampening
    # High FX volatility often correlates with broader market fragility; dampen signal during these periods
    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta)

    # 4. Combined Alpha: Balance residual momentum, liquidity pressure, and regime control
    # Weights selected to prioritize residual trend stability over noisy microstructure indicators
    raw_alpha = (0.6 * trend_signal) + (0.4 * v_pressure)
    filtered_alpha = raw_alpha * regime_filter

    # 5. Smoothing: Decaying linear window to reduce annual turnover
    # 60-day window chosen specifically to keep turnover regularizer below 0.05 targets
    smoothed_alpha = DECAYLINEAR(filtered_alpha, 60)

    # Final cross-sectional rank
    return RANK(smoothed_alpha)