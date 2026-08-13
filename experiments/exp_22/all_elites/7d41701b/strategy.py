from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data: close, open, and volume to calculate overnight and liquidity signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Overnight Gap Alpha: capture microstructure friction/information over the overnight period
    # Overnight returns are often mean-reverting or trend-following, providing unique alpha
    gap = (o / c.shift(1)) - 1.0
    
    # 2. Abnormal Volume: rank of volume relative to 20-day trend to detect liquidity shocks
    # Using rank-based volume measure to avoid sensitivity to absolute trading spikes
    vol_rank = RANK(v)
    vol_norm = vol_rank / DECAYLINEAR(vol_rank, 20)
    
    # 3. Alpha construction: Combine overnight signal with abnormal volume
    # ZSCORE ensures both components have comparable cross-sectional influence
    alpha = ZSCORE(gap) + ZSCORE(vol_norm)
    
    # 4. Smoothing: 7-day decay to reduce turnover while capturing faster decay of information
    # DECAYLINEAR provides more weight to recent bars than standard EMA
    final_factor = DECAYLINEAR(RANK(alpha), 7)
    
    return final_factor