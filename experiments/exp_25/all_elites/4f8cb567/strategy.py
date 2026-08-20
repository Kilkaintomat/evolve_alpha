from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure component: VWAP Pressure (Close / VWAP - 1)
    # Captures price divergence relative to daily volume weighted average price
    # This measures intraday liquidity friction and price exhaustion
    vwap_pressure = (c / (vwap + 1e-9)) - 1
    
    # 2. Exogenous context: USDRUB momentum
    # Captured as the 10-bar return of the currency to gauge macro sentiment
    # USDRUB is a key driver for specific market regimes in Russian equities
    fx_mom = usdrub / SHIFT(usdrub, 10) - 1
    
    # 3. Microstructure-macro interaction
    # We interact the VWAP pressure with FX momentum to condition the signal
    # If the currency is strengthening/weakening, it affects the liquidity demand
    raw_signal = ZSCORE(vwap_pressure) * fx_mom
    
    # 4. Smoothing to ensure persistence and reduce turnover cost
    # EMA(10) provides a balance between reactivity and stability
    smoothed = EMA(raw_signal, 10)
    
    # Return the cross-sectional ranking
    # Focusing on the relative performance ordering across the 50-name liquid universe
    return RANK(smoothed)