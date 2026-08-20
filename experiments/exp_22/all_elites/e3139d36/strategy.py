from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, EMA, LOG

# Alpha#3: Microstructure-Liquidity Adjusted Reversal
def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking required data fields for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Microstructure Spread proxy (Corwin-Schultz logic)
    # Using high/low ratios to estimate daily volatility and liquidity
    hl_ratio = (LOG(h) - LOG(lo))**2
    spread = EMA(hl_ratio, 5) # 5-bar rolling EWMA of volatility
    
    # 2. Volume-Price Interaction
    # Using log-volume changes to isolate liquidity shocks
    vol_chg = LOG(v) - LOG(v.shift(1))
    
    # 3. Factor Construction
    # Correlate liquidity shocks with price-positioning
    # We use a 10-bar window to capture transient microstructure persistence
    raw_signal = TS_CORR(RANK(vol_chg), RANK(spread), 10)
    
    # 4. Smoothing and Turnover Reduction
    # EWMA ensures the signal doesn't flip abruptly bar-over-bar
    # This stabilizes the ranking and reduces transaction costs in the long-only book
    final_factor = EMA(raw_signal, 10)
    
    # Return with negative sign to represent reversal (the standard anomaly)
    return -1.0 * final_factor