from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to construct microstructure pressure signals
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate microstructure pressure: the deviation of price from the volume-weighted average price.
    # A positive spread indicates price pushed above VWAP, often suggesting liquidity-driven momentum.
    # We use (close - vwap) / vwap to get a scale-invariant measure of premium/discount to volume.
    pressure = (close - vwap) / (vwap + 1e-12)
    
    # Apply a medium-term EMA (20-day span) to smooth daily jitter and reduce signal turnover.
    # This addresses the high-churn issues identified in the parent factors.
    smoothed_pressure = EMA(pressure, span=20)
    
    # Apply ZSCORE cross-sectionally to ensure the factor is normalized each day, 
    # facilitating the long-only/beta-neutral book requirements.
    return ZSCORE(smoothed_pressure)