from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interaction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate intraday price deviation from VWAP
    # This captures potential liquidity pressure or institutional flow imbalances
    price_pressure = (c - vwap) / c
    
    # Calculate Amihud-like sensitivity: price pressure scaled by daily turnover ratio
    # High values suggest significant price movement relative to shares traded
    amihud_weighted = price_pressure / (turnover + 1e-6)
    
    # Apply cross-sectional ranking per day to normalize across the universe
    ranked_signal = RANK(amihud_weighted)
    
    # Use DECAYLINEAR to smooth the ranking over a 10-day window
    # This reduces signal churn and lowers the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(ranked_signal, 10)
    
    return smoothed_signal