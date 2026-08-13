from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for rapid vectorization
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Intraday momentum (price pressure relative to VWAP) captures mean reversion/exhaustion
    intraday_pressure = (close / vwap) - 1

    # Overnight gap drift (Open vs Previous Close) highlights microstructure overnight shifts
    overnight_drift = (open_p / prev_close) - 1

    # Parkinson Volatility provides a robust proxy for idiosyncratic dispersion
    # Normalized range (high/low) squared
    range_log = np.log((high / low).clip(lower=1e-6))
    parkinson_vol = 0.5 * (range_log**2)

    # Composite signal construction: combining drift and pressure components
    # Scaling by volatility ensures we penalize high-dispersion, noisy regimes
    raw_signal = (intraday_pressure + overnight_drift) / (parkinson_vol + 1e-4)

    # Smoothing with 20-bar EMA to control turnover while responding faster than the 60-bar window
    # This balances the need for alpha decay with execution cost management
    smoothed = EMA(raw_signal, 20)

    # Final cross-sectional ranking to force a well-behaved input for the beta-neutral projection
    return ZSCORE(RANK(smoothed))