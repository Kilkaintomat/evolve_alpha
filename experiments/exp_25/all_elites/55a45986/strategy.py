from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and range data for alpha signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
    # Measures intraday price range as a proxy for microstructure volatility
    parkinson = np.square(np.log(h / (l + 1e-9))) / (4 * np.log(2))
    
    # Normalize volatility using ZSCORE to prevent outliers from distorting the displacement ratio
    z_parkinson = ZSCORE(parkinson)

    # Calculate two components of displacement: Intraday and Overnight gap
    # Overnight gap captures information asymmetry arriving before market open
    intraday_disp = (c - o).abs()
    overnight_disp = (o - prev_c).abs()
    total_disp = intraday_disp + overnight_disp

    # Signal: Total price displacement relative to Z-scored Parkinson range
    # High return with normalized low range indicates a strong, sustainable trend
    raw_signal = total_disp / (z_parkinson + 1.0) # Add 1 to keep denominator stable
    
    # Rank the signal directly to maintain ordinal consistency across market regimes
    factor = RANK(raw_signal)

    # Apply DECAYLINEAR smoothing (5-day window) to reduce daily churn and transaction costs
    # This provides a more reactive signal than 20-day EMA, decreasing lag
    smoothed = DECAYLINEAR(factor, 5)

    # Final normalization by cross-sectional ZSCORE for scale robustness
    return ZSCORE(smoothed)