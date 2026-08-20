from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)
    
    # Capture overnight gaps as they often signal microstructure shifts
    # Gap ratio provides a normalized entry-point shock signal
    gap = (o - prev_c) / prev_c
    
    # VWAP deviation represents institutional execution pressure
    # If close is consistently below VWAP, it suggests seller-dominated pressure
    price_pressure = (c - vwap) / vwap
    
    # Combine the gap and the pressure normalized by rank
    # RANK() creates a cross-sectional signal robust to outliers
    combined_signal = RANK(gap) + RANK(price_pressure)
    
    # Use a shorter DECAYLINEAR to preserve signal longevity while
    # significantly increasing responsiveness compared to previous 20-day windows
    # Horizon 5 allows capturing short-term microstructure alpha before it decays
    return DECAYLINEAR(combined_signal, 5)