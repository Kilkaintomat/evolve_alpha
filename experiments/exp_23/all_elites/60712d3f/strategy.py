from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, flow, and macro context data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Robust liquidity proxy: ratio of average absolute return to average ruble turnover
    # TS_MEAN over 20 days reduces noise found in daily Amihud measures
    avg_ret_abs = TS_MEAN(ret.abs(), 20)
    avg_val = TS_MEAN(val, 20)
    liquidity_proxy = avg_ret_abs / (avg_val + 1e-12)

    # Microstructure inefficiency: Deviation from VWAP relative to price
    # Scaling by (c + 1e-12) normalizes the spread
    vwap_spread = (vw - c) / (c + 1e-12)

    # Combine spread with inverse liquidity to filter for tradeable microstructure anomalies
    # Signal is dampened in illiquid stocks to prevent execution slippage
    raw_signal = vwap_spread / (liquidity_proxy + 1e-12)

    # Macro-conditioned tilt: incorporate USDRUB trend to align with foreign exchange regimes
    # This provides an exogenous bias to the microstructure signal
    macro_trend = SIGN(usdrub - usdrub.shift(20))
    tilted_signal = raw_signal * macro_trend

    # Apply longer DECAYLINEAR (90 days) to lower signal turnover and prioritize slow-moving trends
    # This balances responsiveness with the 0.0025 turnover penalty
    smoothed_signal = DECAYLINEAR(tilted_signal, 90)

    # Cross-sectional ranking for long-only book stability
    return RANK(smoothed_signal)