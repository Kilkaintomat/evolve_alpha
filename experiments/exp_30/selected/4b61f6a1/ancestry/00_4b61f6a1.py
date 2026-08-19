from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interaction
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    
    # Calculate Price Pressure: Close vs VWAP
    # Deviation from vwap is a classic micro-structure indicator of intraday order imbalance
    pressure = (c / v) - 1.0
    
    # Calculate Relative Turnover as a liquidity proxy
    # Using EMA to smooth liquidity and reduce noise in the rank calculation
    smooth_turnover = EMA(t, 20)
    
    # Combine pressure and turnover to prioritize names with high-conviction pressure
    # ZSCORE ensures the factor is cross-sectionally stable, reducing churn
    factor = RANK(pressure) * ZSCORE(smooth_turnover)
    
    # Return the factor as a cross-sectional ranking for the harness
    return factor