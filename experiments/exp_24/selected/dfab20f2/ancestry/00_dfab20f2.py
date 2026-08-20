from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # 1. Decomposition: Overnight gap and Intraday momentum
    # Captured as separate components to differentiate regime information
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    intraday_ret = (c - o) / (o + 1e-9)
    
    # 2. Beta-neutral residual return (60-day window)
    # Shortening the window to 60 days to align with recency-weighted performance
    beta = REGBETA(ret, mkt_ret, 60)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # 3. Microstructure signals
    exec_pressure = (c - vwap) / (c + 1e-9)
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Combine signals and standardize
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) + ZSCORE(overnight_gap) + ZSCORE(intraday_ret) - ZSCORE(impact_bias)
    
    # 4. Parkinson range volatility (20-day window)
    # Shortening to 20 days for more rapid adjustment to volatility shocks
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(20).mean()
    
    # Apply scaling and smoothing
    # DECAYLINEAR(20) provides faster turnover compared to the legacy 60-day configuration
    adaptive = raw_signal / (parkinson_vol + 1e-9)
    smoothed = DECAYLINEAR(adaptive, 20)
    
    # Final cross-sectional rank for long-only eligibility
    return RANK(smoothed)