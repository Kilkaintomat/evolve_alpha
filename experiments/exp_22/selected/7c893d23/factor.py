from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Residualized Return: Use 252-day beta to strip out market exposure
    beta = REGBETA(ret, mkt, 252)
    resid = ret - beta.shift(1) * mkt

    # 2. Volume-Weighting: Amplify high-conviction moves
    # Use 60-day relative volume to gauge liquidity intensity
    rel_vol = vol / (TS_MEAN(vol, 60) + 1e-9)
    vol_weighted_resid = resid * rel_vol

    # 3. Microstructure Anchor: Price vs VWAP gap
    # Indicates intraday mean-reversion pressure
    gap = (close - vwap) / (vwap + 1e-9)

    # 4. Volatility Normalization: Use Parkinson range for robust risk-scaling
    # Parkinson range volatility is less skewed by outliers than STD
    parkinson_vol = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    vol_scale = 1.0 / (TS_MEAN(parkinson_vol, 20) + 1e-9)

    # 5. Composite Alpha: Blend of low-freq momentum and micro-reversion
    # Use DECAYLINEAR to smooth the trend component and decrease turnover
    alpha = (DECAYLINEAR(vol_weighted_resid, 60) - 0.5 * RANK(gap)) * vol_scale

    # Final cross-sectional ranking
    return RANK(alpha)