from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Volume-Weighted Momentum: Captures persistent institutional flow
    # Using 20-day window to balance trend capture and lagging indicators
    vol_mom = TS_SUM(r * v, 20) / (TS_SUM(v, 20) + 1e-9)
    
    # 2. Volume-Adjusted Reversal: 5-day window to capture microstructure mean-reversion
    # Scaled by volume to differentiate between low-conviction noise and true exhaustion
    rev_5d = -ZSCORE(r.rolling(5).sum())
    vol_adj_rev = rev_5d * (v / (TS_MEAN(v, 60) + 1e-9))
    
    # 3. Dynamic Liquidity Sensitivity: Normalize components to avoid variance dominance
    # Z-scoring ensures components are equally weighted before synthesis
    alpha = ZSCORE(vol_mom) + ZSCORE(vol_adj_rev)
    
    # 4. Smoothing: Increased DECAYLINEAR window to 60 days to reduce turnover
    # Balances persistence with the need for responsiveness to regime shifts
    smoothed_alpha = DECAYLINEAR(alpha, 60)
    
    # Return RANK to maintain stable cross-sectional distribution for downstream beta-neutral book
    return RANK(smoothed_alpha)