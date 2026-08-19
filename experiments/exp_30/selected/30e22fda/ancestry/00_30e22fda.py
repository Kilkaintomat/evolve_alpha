from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price pressure (close vs vwap)
    # A positive deviation suggests short-term buying exhaustion, a negative one suggests selling exhaustion
    price_pressure = (c / v) - 1
    
    # Use USDRUB to normalize signal intensity based on macro regime
    # High FX volatility often correlates with higher intraday noise in MOEX stocks
    usdrub = panel['usdrub'].unstack('secid')
    macro_vol = TS_STD(usdrub, 20)
    
    # Apply a volatility-weighted mean reversion filter
    # We focus on the deviation from VWAP, filtered by the macro environment
    # The inverse sign is used for mean reversion
    raw_signal = - (price_pressure / (macro_vol + 1e-9))
    
    # Smoothing the signal with a 40-bar EMA to reduce turnover and align with commission costs
    # This addresses the high turnover of the original RSI-like approach
    smoothed_signal = EMA(raw_signal, 40)
    
    # Normalize across the cross-section to maintain stable rank dynamics
    return ZSCORE(smoothed_signal)