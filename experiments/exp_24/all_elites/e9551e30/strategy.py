from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Microstructure: Normalized execution pressure (Close/VWAP)
    pressure = ZSCORE((c - vwap) / (c + 1e-9))
    
    # 2. Beta-neutral residual return: 252-day window for stability
    # Longer window reduces beta-noise in the residual alpha calculation
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_ret = ZSCORE(ret - beta.shift(1) * mkt_ret)
    
    # 3. Overnight gap signal: Volatility-adjusted using Parkinson range
    # Parkison volatility filters out gap noise from low-liquidity regimes
    parkinson_vol = (np.log(h / (l + 1e-9))**2).rolling(20, min_periods=5).mean()
    gap_raw = (o - prev_c) / (prev_c + 1e-9)
    gap = ZSCORE(gap_raw / (parkinson_vol + 1e-3))
    
    # 4. Additive signal assembly: ZSCORE normalization prevents multiplicative explosion
    # Weights reflect relative information quality of components
    raw_signal = 0.4 * alpha_ret + 0.3 * pressure + 0.3 * gap
    
    # 5. Smoothing: 15-day DECAYLINEAR window to balance churn and responsiveness
    # This stabilization improves signal persistence and reduces turnover costs
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # Final cross-sectional rank for long-only book participation
    return RANK(smoothed)