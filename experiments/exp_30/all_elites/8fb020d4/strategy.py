from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, DECAYLINEAR, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract price and turnover metrics
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Normalize liquidity using value to handle cross-sectional share price variance
    # This provides a more consistent measure of liquidity pressure than raw volume
    liquidity_pressure = value / (close.replace(0, 1e-6))
    
    # Distance to high as a momentum-reversal anchor
    # Captures mean-reversion tendencies when prices are far from recent highs
    dist_to_high = close / (TS_MAX(high, 252).replace(0, 1e-6))
    
    # Interaction term: combine microstructure pressure with momentum-reversal
    # Using negative correlation logic to bet against high pressure and high relative price
    raw_signal = -1.0 * EMA(liquidity_pressure, 100) * dist_to_high
    
    # Smooth the signal to ensure persistence and reduce turnover penalties
    # 90-bar window provides a middle ground for information decay vs staleness
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # ZSCORE for stable cross-sectional ranking
    # Normalization ensures the book maintains equal weight distribution
    return ZSCORE(smoothed_signal)