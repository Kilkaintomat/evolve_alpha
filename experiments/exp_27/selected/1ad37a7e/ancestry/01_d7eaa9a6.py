from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close and vwap to calculate price divergence
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Calculate raw divergence of price from volume-weighted average price
    # v is guaranteed to be available for liquid names
    divergence = (c / (v + 1e-12)) - 1.0
    
    # Apply EMA to smooth the signal, reducing turnover and noise
    # We use a 10-day window to maintain signal responsiveness while curbing churn
    smoothed_divergence = EMA(divergence, 10)
    
    return smoothed_divergence