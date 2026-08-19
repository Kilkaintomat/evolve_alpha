from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday momentum (open to current close)
    intraday_ret = (c / o) - 1
    
    # Price pressure: relative gap between close and vwap (liquidity-based reversal)
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    pressure = (c / v) - 1
    
    # Combined alpha: combine overnight gap reversal and intraday pressure
    # We inverse the components to capture reversal dynamics
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 20 bars)
    smoothed_alpha = EMA(raw_alpha, 20)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_alpha)