from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and liquidity metrics into wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of reversal: overnight gap and intraday pressure
    # Overnight gap reversal: high gap often leads to mean reversion
    overnight_ret = (o / SHIFT(c, 1)) - 1
    # Intraday pressure: distance from VWAP (liquidity friction proxy)
    intraday_pressure = (c / v) - 1
    
    # Base reversal signal
    raw_alpha = - (overnight_ret + intraday_pressure)
    
    # Amihud-style liquidity conditioning: 
    # We scale by (abs(ret) / value) to prioritize reversal in names where 
    # price moves are not supported by high ruble turnover (price discovery noise).
    # Replacing 0 with small constant to avoid division errors.
    liquidity_filter = (ret.abs() / val.replace(0, 1e-6))
    conditioned_alpha = raw_alpha * liquidity_filter
    
    # Smoothing with a longer decay (60 bars) to curb signal turnover 
    # and improve information decay horizon (from 2.3 bars to higher).
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 60)
    
    # Cross-sectional normalization to ensure stable ranking across names
    return ZSCORE(smoothed_alpha)