from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Factor: Liquidity-Adjusted Price Deviation Trend.
    Mechanism: Uses the close/vwap ratio as a proxy for intraday price pressure, 
    smoothed over 90 days to capture persistent microstructure effects.
    """
    # Unstacking columns for fast cross-sectional computation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate price deviation from VWAP as the microstructure core
    # 1e-9 safety constant avoids division by zero in illiquid names
    price_pressure = (close / (vwap + 1e-9)) - 1.0
    
    # Smooth the pressure signal over 90 days to ensure temporal stability
    # EMA is used to give more weight to recent days while keeping historical context
    smoothed_pressure = EMA(price_pressure, 90)
    
    # Multiply by turnover to prioritize names with meaningful liquidity 
    # and filter out noisy, low-volume price movements
    factor = smoothed_pressure * turnover
    
    # Return the wide factor (begin x secid) for the cross-sectional ranking
    return factor