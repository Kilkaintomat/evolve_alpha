from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data and unstack to wide format (begin x secid)
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    value = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap Anomaly: measures overnight sentiment diffusion
    # Gap captures information that reacts to news/events outside trading hours
    gap = (open_p / SHIFT(close, 1)) - 1
    
    # 2. Microstructure: Amihud Illiquidity proxy (1-month rolling)
    # High illiquidity indicates potential for price-reversal or noise (Amihud)
    amihud = (ret.abs() / (value + 1e-6)).rolling(20).mean()
    
    # 3. Liquidity-Weighted Gap Signal
    # We scale the gap by inverse illiquidity to favor high-conviction trades
    # Filtering out illiquid gaps reduces noise-driven turnover
    raw_signal = gap / (amihud + 1e-9)
    
    # 4. Smoothing: EMA(60) ensures long-term persistence and reduces turnover
    # The 60-day window target aligns with the requirement for slow, stable signals
    smoothed = EMA(raw_signal, span=60)
    
    # 5. Final cross-sectional rank
    # Using rank ensures the signal is normalized across the cross-section
    # and provides a consistent input for the beta-neutral projection
    return RANK(smoothed)