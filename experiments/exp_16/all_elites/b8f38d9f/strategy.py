from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, DECAYLINEAR
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data to wide format (begin x secid)
    # Using volume to capture price-volume interplay
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate volume-based pressure (momentum) over a 63-bar window
    # This captures the direction of volume flow relative to price movement
    dv = v - SHIFT(v, 1)
    vol_momentum = TS_SUM(GREATER(dv, 0.0), 63) / (TS_SUM(dv.abs(), 63) + 1e-12)
    
    # Calculate liquidity-aware price deviation (VWAP pressure)
    # Acts as a filter to ensure we act on price deviations supported by volume
    vwap_pressure = (c / (vwap + 1e-12)) - 1.0
    
    # Combine the volume momentum with the microstructure pressure
    # Apply DECAYLINEAR to smooth the factor for long-term consistency
    # 63 bars provides a slow, predictable decay profile for rank stability
    combined_factor = vol_momentum * vwap_pressure
    return DECAYLINEAR(combined_factor, 63)