from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure-based signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. VWAP Price Pressure: measure how much the close price deviates from the average execution price.
    # Persistent deviations often indicate liquidity imbalances.
    vwap_pressure = (close / vwap) - 1.0
    
    # 2. Smooth the signal to filter out microstructure noise and improve persistence.
    # Using a 60-bar window (approx 3 months of trading) to capture more stable anomaly regimes.
    smoothed_pressure = EMA(vwap_pressure, 60)
    
    # 3. Apply a decay linear filter to further stabilize the ranking and reduce turnover.
    # This forces the signal to have a longer memory, lowering the annual churn rate.
    final_factor = DECAYLINEAR(smoothed_pressure, 60)
    
    # 4. Normalize across the cross-section to ensure robust ranking for the long-only book.
    # ZSCORE transforms the signal into a relative ranking space per bar.
    return ZSCORE(final_factor)