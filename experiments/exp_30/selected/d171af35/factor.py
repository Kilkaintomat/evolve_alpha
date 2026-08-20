from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Overnight gap return (previous close to open)
    # Captures sentiment leakage during non-trading hours
    overnight_ret = (o / SHIFT(c, 1)) - 1
    
    # Intraday momentum (open to current close)
    # Captures the main session price trend
    intraday_ret = (c / o) - 1
    
    # Price pressure: relative gap between close and vwap
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    pressure = (c / v) - 1
    
    # Combined raw alpha as a mean-reverting signal
    # We flip the sign because these components typically exhibit reversal at the hourly scale
    raw_alpha = - (overnight_ret + intraday_ret + pressure)
    
    # Liquidity-conditioned smoothing
    # We divide by turnover (offset by 1e-6) to normalize by activity levels
    # and apply a 60-bar EMA to extend the decay horizon and reduce turnover
    liquidity_adj = raw_alpha / (turnover + 1e-6)
    smoothed_alpha = EMA(liquidity_adj, 60)
    
    # Final cross-sectional normalization ensures the factor output is robust
    # to cross-sectional shifts and maintains a stable ranking for the book
    return ZSCORE(smoothed_alpha)