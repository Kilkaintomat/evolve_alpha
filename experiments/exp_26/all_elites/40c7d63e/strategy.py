from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # 1. Residual Return Calculation
    # Using beta-neutrality to isolate specific firm alpha
    beta = REGBETA(ret, mkt_ret, 252)
    resid = ret - beta.shift(1) * mkt_ret
    
    # 2. Amihud Illiquidity Proxy
    # Captures microstructure friction, a more stable signal than VWAP divergence
    amihud = (resid.abs() / (value + 1e-6)).rolling(60).median()
    
    # 3. Microstructure Signal Interaction
    # Multiply residual return by inverse Amihud to weight for quality/liquidity
    # This targets the alpha premium of slightly less liquid, but persistent names
    raw_alpha = resid * (1.0 / (1.0 + amihud))
    
    # 4. Smoothing and Turnover Control
    # Reduced window to 15 to improve freshness while maintaining stability
    smoothed = EMA(raw_alpha, span=15)
    
    # 5. Robust Normalization
    # Using ZSCORE instead of power transformations to prevent extreme tilts
    # The signal is inverted to align with the observed negative sign of the previous iteration
    return -ZSCORE(smoothed)