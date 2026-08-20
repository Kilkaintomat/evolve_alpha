from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # adj_close is preferred for return calculations; value for liquidity adjustment
    close = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    
    # Path Quality: 20-day liquidity-adjusted momentum
    # Dividng by value acts as a proxy for Amihud illiquidity impact 
    # to capture microstructure-sensitive trends.
    mom = (close - SHIFT(close, 20)) / val
    
    # Normalize the cross-section to remove cross-sectional outliers.
    norm_mom = ZSCORE(mom)
    
    # Volatility Scaling: scale signal by its rolling 20-period volatility.
    # This addresses the regime-dependency of the strategy (Martin ratio improvement).
    vol = TS_STD(ret, 20).replace(0.0, 1e-6)
    scaled_mom = norm_mom / vol
    
    # Smoothing: 20-day EMA to increase signal persistence and decrease turnover.
    # High autocorrelation (>0.9) targets lower transaction costs.
    smoothed_factor = EMA(scaled_mom, 20)
    
    # Return the wide cross-sectional factor (begin x secid).
    return smoothed_factor