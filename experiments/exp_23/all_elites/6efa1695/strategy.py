from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format for cross-sectional computation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Parkinson range as a robust proxy for intraday volatility
    # Using a 60-day mean to reduce sensitivity to recent noise
    prange = (h / (lo + 1e-6)).rolling(60).mean()

    # 2. Intraday price pressure indicator (Close vs VWAP)
    # Captures microstructure frictions where price diverges from average trade execution
    price_pressure = (c - vwap) / (c + 1e-6)

    # 3. Volume-weighted trend intensity
    # Ratio of volume to recent mean to identify liquidity-backed moves
    vol_ratio = v / v.rolling(60, min_periods=30).mean()

    # 4. Combined signal with volatility suppression
    # Multiply pressure by volume ratio to confirm conviction behind divergence
    combined = (price_pressure * vol_ratio) / (prange + 1e-6)

    # 5. Increased smoothing window to 90 to lower turnover regularizer penalty
    # Using a long lookback ensures signal persistence and reduces churn
    smoothed = DECAYLINEAR(combined, 90)

    # 6. Residualize against market beta to isolate stock-specific alpha
    # Adaptive beta calc using 60-day window for standard risk neutrality
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed - (beta.shift(1) * mkt)

    # 7. Final cross-sectional RANK for stability
    return RANK(factor)