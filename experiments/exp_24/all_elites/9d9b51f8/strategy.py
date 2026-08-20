from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SHIFT, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs for return-based microstructure analysis
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Component 1: Execution pressure (return-based deviation from vwap)
    exec_pressure = (c - vwap) / (c + 1e-9)
    
    # Component 2: Beta-neutral residual return
    # Estimate beta using 252 days and correct the return
    beta = REGBETA(ret, mkt_ret, 252)
    alpha_ret = ret - beta.shift(1) * mkt_ret
    
    # Component 3: Liquidity-weighted impact (using turnover normalized by return)
    # Normalizing turnover by price to ensure scale-neutrality
    impact_bias = (val / (vol + 1e-9)) / (c + 1e-9)
    
    # Normalize components using ZSCORE to maintain cross-sectional consistency
    # Combine microstructure signals with residual alpha
    raw_signal = ZSCORE(exec_pressure) + ZSCORE(alpha_ret) - ZSCORE(impact_bias)
    
    # Use Parkinson range volatility to measure regime-specific noise
    # We use a longer 120-day window to better differentiate market regimes
    parkinson_vol = (np.log(h / (lo + 1e-9))**2).rolling(120).mean()
    
    # Scale signal by volatility and apply DECAYLINEAR smoothing
    # DECAYLINEAR helps reduce turnover by giving more weight to recent consistent trends
    adaptive_signal = raw_signal / (parkinson_vol + 1e-9)
    smoothed_signal = DECAYLINEAR(adaptive_signal, 60)
    
    # Return final rank for long-only book eligibility
    return RANK(smoothed_signal)