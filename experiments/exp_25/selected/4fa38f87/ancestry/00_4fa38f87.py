from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices necessary for range-based microstructure signals
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    
    # Parkinson volatility proxy: (High - Low) / Close
    # This captures intraday range and volatility, providing structural signals independent of price momentum.
    parkinson_vol = (h - l) / (c + 1e-9)
    
    # Smoothing the signal to reduce daily churn and meet the target turnover range (approx 10x annualized).
    # A long-horizon decay ensures we only trade on persistent volatility anomalies.
    smoothed_vol = DECAYLINEAR(parkinson_vol, 60)
    
    # Return the cross-sectional rank of the signal to ensure consistent book weighting and neutrality.
    # Using RANK keeps the factor bounded and prevents outlier influence on the long-only book.
    return RANK(smoothed_vol)