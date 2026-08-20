from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for pressure calculation
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate price-volume divergence (VWAP pressure normalized by liquidity)
    # Divergence from VWAP is a classic indicator of transient liquidity imbalances
    pressure = (c / (vw + 1e-12)) - 1.0
    
    # Smooth the signal using a 10-bar linear decay to reduce churn
    # This increases rank autocorrelation, targeting a reduction in annual turnover
    smoothed_pressure = DECAYLINEAR(pressure, 10)
    
    # Use RANK to keep the signal cross-sectionally stable and comparable across the pool
    # We utilize rank to ensure we are ordering names by relative pressure, not absolute magnitude
    return RANK(smoothed_pressure)