from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, TS_MEAN, CORR, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and cache for performance
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Dynamic Residualized Price Pressure
    # Calculate raw price pressure and neutralize it against market beta
    raw_pressure = (vwap - c) / (c + 1e-9)
    beta = REGBETA(raw_pressure, mkt_ret, 252)
    residual_pressure = raw_pressure - (beta * mkt_ret)

    # 2. Abnormal Turnover for liquidity shock detection
    # Scaled by 60d mean to capture relative volume anomalies
    abnormal_turnover = turnover / (TS_MEAN(turnover, 60) + 1e-9)

    # 3. Macro-Regime Sensitivity Filter
    # Use correlation with Brent to isolate stocks sensitized to commodity shocks
    macro_sensitivity = CORR(ret, brent, 60)

    # 4. Signal Fusion
    # Combine microstructure imbalance with turnover and commodity sensitivity
    combined_signal = residual_pressure * abnormal_turnover * macro_sensitivity

    # 5. Long-Horizon Smoothing
    # DECAYLINEAR(60) reduces signal noise and churn compared to 10-day EMA
    smoothed_signal = DECAYLINEAR(combined_signal, 60)

    # Return cross-sectional rank for stable long-only book
    return RANK(smoothed_signal)