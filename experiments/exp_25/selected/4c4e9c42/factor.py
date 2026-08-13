from __future__ import annotations
import pandas as pd
from helper import SMA_CN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Calculate volume-weighted price pressure anomaly (close vs vwap)
    # This captures liquidity-induced shocks and mean-reversion tendencies
    price_pressure = (c - vw) / c
    
    # Use a longer lookback window (60 days) to smooth out micro-structural noise
    # and improve the information horizon, as per insight on short horizons.
    smoothed_pressure = SMA_CN(price_pressure, 60, 1)
    
    # Rank cross-sectionally to ensure the factor is relative and robust
    # to market-wide regime shifts.
    factor = RANK(smoothed_pressure)
    
    return factor