from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: high, low, and value turnover
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    
    # 1. Corwin-Schultz spread estimator (simplified version)
    # Captures microstructure friction as the ratio of high-low price range
    log_hl = np.log(h / (l + 1e-9))
    log_hl_sum = log_hl + log_hl.shift(1)
    spread_est = np.sqrt(log_hl_sum**2 / 8) - np.sqrt(log_hl_sum / 4)
    
    # 2. Abnormal volume shock
    # Identifies sudden changes in institutional liquidity
    avg_v = TS_MEAN(v, 60)
    vol_shock = v / (avg_v + 1e-9)
    
    # 3. Combine: Spread measures cost, vol_shock measures momentum arrival
    # Inverse of spread acts as a quality filter for institutional conviction
    raw_signal = vol_shock / (spread_est + 1e-9)
    
    # 4. Smoothing: Reduced decay window to 40 bars
    # Balances signal responsiveness with turnover regularizer constraints
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)
    
    # 5. Final cross-sectional ranking
    # Standard rank for long-only book stability
    return RANK(smoothed_alpha)