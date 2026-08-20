from __future__ import annotations
import numpy as np
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key data series; unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # Calculate VWAP divergence: a measure of price-liquidity friction
    # A positive value implies price is above VWAP (buying pressure)
    liquidity_pressure = (c - vwap) / (vwap + 1e-9)

    # Beta-residualize returns to isolate stock-specific alpha from market noise
    # Using a 250-bar rolling window for beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Combine liquidity pressure with residual returns to focus on non-market alpha
    # This interaction identifies stocks with abnormal liquidity trends adjusted for beta
    raw_signal = liquidity_pressure * res_ret.rolling(5).mean()

    # Apply a regime filter based on Brent price trends (60-day window)
    # This modulates the factor sign to align with macro environments
    brent_trend = (brent - brent.shift(60)) / (brent.shift(60) + 1e-9)
    regime_modulated = raw_signal * np.sign(brent_trend)

    # Smooth the signal with DECAYLINEAR to lower turnover and improve persistence
    # 40-day window provides a balance between responsiveness and stability
    smoothed_signal = DECAYLINEAR(regime_modulated, 40)

    # Standardize cross-sectionally to ensure consistent rankings across the universe
    return ZSCORE(smoothed_signal)