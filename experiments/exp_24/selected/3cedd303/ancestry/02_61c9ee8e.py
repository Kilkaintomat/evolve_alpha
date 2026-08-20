from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core signals for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Idiosyncratic Residual Trend: Beta-neutralize returns over 63 bars
    # Captured using a shorter window to stay responsive to regime changes
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret
    trend_signal = resid_ret.rolling(60).mean() / (resid_ret.rolling(60).std() + 1e-9)

    # 2. VWAP Price Pressure: Close relative to volume-weighted average price
    # Captures microstructure divergence without relying on raw volume volatility
    v_pressure = (adj_close - vwap) / (adj_close + 1e-9)

    # 3. Cross-sectional Volatility Normalization: Dampen alpha in volatile states
    # TS_STD of the residual returns helps stabilize the alpha during regime shifts
    vol_norm = 1.0 / (TS_STD(resid_ret, 60) + 1e-9)

    # 4. Macro Regime Filter: Cross-sectional FX sensitivity proxy
    # Dampen signals when USD-RUB volatility exceeds rolling norm
    usd_delta = (usdrub - usdrub.shift(20)).abs() / (usdrub.rolling(60).std() + 1e-9)
    regime_filter = 1.0 / (1.0 + usd_delta)

    # 5. Combined Alpha: Balance momentum, microstructure, and volatility guards
    raw_alpha = (0.5 * trend_signal + 0.5 * v_pressure) * vol_norm
    filtered_alpha = raw_alpha * regime_filter

    # 6. Smoothing: Moderate decay linear window (40 bars)
    # Reduces turnover while keeping the information horizon fresh
    smoothed_alpha = DECAYLINEAR(filtered_alpha, 40)

    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed_alpha)