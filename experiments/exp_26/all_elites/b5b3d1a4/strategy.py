from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, LOG, SHIFT, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required fields as wide panels
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure component: Close vs VWAP pressure
    # Measures short-term price dislocation at the close relative to volume-weighted average.
    # Using ZSCORE to normalize cross-sectionally for stable combined weight.
    pressure = ZSCORE((c - vwap) / (c + 1e-9))
    smoothed_pressure = TS_MEAN(pressure, 5)
    
    # 2. Information persistence component: 30-day Volume-Price correlation
    # Captures longer-term accumulation/distribution dynamics (Alpha158 style principle).
    pr = c / SHIFT(c, 1)
    vr = LOG(v / SHIFT(v, 1) + 1)
    persistence = ZSCORE(TS_CORR(pr, vr, 30))
    
    # 3. Combined Factor: Aggregating components
    # We flip the sign of the pressure component as empirical evidence suggests 
    # that price-VWAP pressure is mean-reverting (selling high-pressure).
    # Summation captures both daily microstructure and 30-day trend information.
    factor = -0.6 * smoothed_pressure + 0.4 * persistence
    
    # Final cross-sectional scaling to improve rank-IC stability
    return ZSCORE(factor)