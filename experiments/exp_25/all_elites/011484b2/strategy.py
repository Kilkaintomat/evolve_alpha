from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    
    # Calculate 20-day price momentum (trend discovery)
    momentum = c - SHIFT(c, 20)
    
    # Calculate abnormal volume to proxy liquidity conviction (60-day window)
    # This weights signal strength by relative execution pressure
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # Combine momentum with volume convinction to ensure signal robustness
    # This filters out low-liquidity noise that drives spurious turnover
    signal = momentum * abnormal_vol
    
    # Return cross-sectional ZSCORE to normalize the factor distribution
    # This ensures the ranking is stable and respects cross-sectional constraints
    return ZSCORE(signal)