from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data for microstructure analysis
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Overnight gap return (previous close to open) 
    # Measures overnight sentiment drift
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Price pressure: relative gap between close and vwap 
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity-driven reversal
    # We normalize this by volume to capture 'abnormal' pressure levels
    pressure = (c / v) - 1
    vol_norm = vol / vol.rolling(60).mean()
    pressure_adj = pressure * vol_norm
    
    # Combined signal for reversal
    # We combine the overnight gap and intraday pressure (reversed)
    # The inverse sign captures the mean-reversion tendency
    raw_alpha = - (overnight_ret + pressure_adj)
    
    # Exponential smoothing to lower turnover and autocorrelation (extended to 40 bars)
    # A longer decay horizon helps mitigate the high cost of frequent signal churn
    smoothed_alpha = EMA(raw_alpha, 40)
    
    # Final cross-sectional normalization for stable rankings
    # Using ZSCORE ensures the factor maintains a consistent distribution across the cross-section
    return ZSCORE(smoothed_alpha)