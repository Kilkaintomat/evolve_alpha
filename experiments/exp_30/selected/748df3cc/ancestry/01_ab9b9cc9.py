from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # VWAP estimation: value / volume, handle potential zero volume with fillna
    vwap = val / vol.replace(0, float('nan'))
    
    # Divergence signal: (VWAP - Close) / Close captures immediate liquidity pressure
    divergence = (vwap - c) / c
    
    # Residualize against market returns to isolate idiosyncratic component
    beta = REGBETA(divergence, mkt, 250)
    residual_signal = divergence - (SHIFT(beta, 1) * mkt)
    
    # Apply 60-bar decay to force persistence and reduce turnover cost
    # This addresses the high-frequency churn identified in previous iterations
    smoothed_signal = DECAYLINEAR(residual_signal, 60)
    
    # Cross-sectional ZSCORE to normalize cross-section for the long-only book
    return ZSCORE(smoothed_signal)