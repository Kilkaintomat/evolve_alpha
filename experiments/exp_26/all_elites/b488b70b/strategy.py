from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for microstructure calculation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Corwin-Schultz Spread estimation
    # The spread is estimated using the ratio of log-range squares over 2 days vs 1 day.
    # This captures the microstructure cost of liquidity as an alpha factor.
    log_range_2d = np.log(high.rolling(2).max() / low.rolling(2).min())**2
    log_range_1d = np.log(high / (low + 1e-9))**2
    
    # Calculate the spread with a sliding window to represent liquidity stress
    # S = (2 * (exp(beta)-1)) / (1 + exp(beta)), where beta is derived from log ranges
    # We use a smoothed version over 20 days to ensure numerical stability.
    beta = (log_range_2d.rolling(20).mean() / 2.0).apply(np.sqrt) + \
           (log_range_1d.rolling(2).mean() / 2.0).apply(np.sqrt)
    
    gamma = (np.log(3.0) / (np.log(2.0))) * beta
    spread = (2.0 * (np.exp(gamma) - 1.0)) / (1.0 + np.exp(gamma))
    
    # 2. Signal Persistence and Smoothing
    # Using a 120-day decay to prioritize long-term micro-anomalies over short-term noise.
    # This addresses the high turnover penalty seen in previous iterations.
    smoothed_signal = DECAYLINEAR(spread, 120)
    
    # 3. Cross-sectional standardization
    # ZSCORE ensures stable ranking across the 50-stock universe for beta-neutral book construction.
    return ZSCORE(smoothed_signal)