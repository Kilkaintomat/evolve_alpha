from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Beta-residualization of returns
    # Neutralize systematic market risk on the return series itself
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - (beta.shift(1) * mkt)

    # 2. Microstructure pressure signal
    # Captures execution pressure via divergence from vwap
    pressure = (c - vwap) / (c + 1e-9)

    # 3. Dynamic volatility scaling
    # Parkinson range volatility proxy for intraday noise level
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    
    # Combine the residual return with the microstructure pressure
    # Scaling pressure by inverse volatility keeps the signal stable in volatile regimes
    raw_alpha = ZSCORE(res_ret) + ZSCORE(pressure / (parkinson_vol + 1e-6))

    # 4. Smoothing and cross-sectional rank
    # Use a faster EMA decay (10) to reduce signal churn compared to 15-day linear decay
    smoothed = EMA(raw_alpha, 10)
    
    # Return the final ranked alpha factor
    return RANK(smoothed)