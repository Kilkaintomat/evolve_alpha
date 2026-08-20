from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = c.pct_change(fill_method=None)

    # 1. Market-neutralization component (REGBETA)
    # Compute beta relative to market and isolate idiosyncratic return residual
    beta = REGBETA(ret, mkt, 60)
    resid = ret - beta.shift(1) * mkt

    # 2. Intraday pressure signal (from Parent 2)
    # Use volume-weighted range pressure, smoothed by EMA to reduce noise
    rng = (h - l).replace(0.0, np.nan)
    pressure = (((c - l) - (h - c)) / rng) * v
    smoothed_pressure = EMA(pressure, 20)

    # 3. Volatility-momentum component (from Parent 1)
    # Use conditional std vs squared residual return to capture regimes
    # Apply a 20-day standard deviation to capture volatility clusters
    vol_signal = (resid.where(resid >= 0, TS_STD(resid, 20))) ** 2

    # 4. Synthesized Alpha
    # Combine the residual momentum trend with scaled intraday liquidity pressure
    # RANK ensures we focus on relative cross-sectional performance
    factor = RANK(vol_signal) + 0.5 * RANK(smoothed_pressure)

    # Return the ranked cross-sectional result
    return RANK(factor)