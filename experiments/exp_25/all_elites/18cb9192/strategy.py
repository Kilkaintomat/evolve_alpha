from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, SCALE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Microstructure signal: Close vs VWAP deviation
    # Measures order flow imbalance and mean-reversion potential
    vwap_pressure = (c - vwap) / (c + 1e-9)
    
    # Macro-regime tilt: Correlation of asset returns with USDRUB
    # Capturing sensitivity to FX shifts which affects Russian market liquidity/risk
    ret = (c / SHIFT(c, 1)) - 1
    macro_tilt = CORR(ret, usdrub, 21)
    
    # Combine signals additively using rank-normalization
    # This creates a robust interaction between microstructure noise and macro-sensitivity
    # The negative sign on VWAP_pressure targets mean-reversion to fair-value
    combined_signal = -RANK(vwap_pressure) + RANK(macro_tilt)
    
    # Aggregate cross-sectionally
    # Use SCALE to preserve the relative signal strength across the liquid universe
    # This ensures the ranking covers the desired 50-name wide cross-section
    return SCALE(RANK(combined_signal))