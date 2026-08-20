from __future__ import annotations

import pandas as pd

from helper import TS_SUM, SHIFT, EMA, ZSCORE
from seed_pools.ops import GREATER


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core liquidity/microstructure components
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate volume-based directional flow signal over a 20-day window
    dv = v - SHIFT(v, 1)
    vol_flow = (TS_SUM(GREATER(dv, 0.0), 20) - TS_SUM(GREATER(-dv, 0.0), 20)) / (TS_SUM(dv.abs(), 20) + 1e-12)
    
    # Capture execution pressure via VWAP-to-close deviation
    # A negative deviation suggests accumulation (price below VWAP)
    pressure = vwap / c - 1.0
    
    # Combine flow and microstructure
    # Smoothing with EMA(20) to ensure rank stability and dampen noise
    combined = vol_flow - pressure
    smoothed_factor = EMA(combined, 20)
    
    # Z-score the cross-section for robust ranking
    return ZSCORE(smoothed_factor)