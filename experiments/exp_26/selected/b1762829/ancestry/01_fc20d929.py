from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, EMA, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: unstacking to wide format for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)
    
    # 1. Decomposition of price action into overnight and intraday components
    # Preserves distinct microstructural information inherent in gaps vs trading day movement
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)
    
    # 2. Microstructure Conviction: rolling 60-day volume-return correlation
    # Using 60-day window to align with universe filter liquidity metrics
    ret = c / c_prev - 1.0
    conviction = CORR(ret, v, 60)
    
    # 3. Robust Volatility Normalization
    # Use rank-based scaling on 60-day trailing volatility to suppress noisy outliers
    vol_damp = TS_RANK(TS_STD(ret, 60), 60)
    
    # 4. Composite Mechanism with decoupled weights
    # Assign differential importance to overnight gaps and intraday trends
    # Applying EMA(60) for long-term trend persistence to reduce rank churn
    trend = EMA(0.4 * gap + 0.6 * intraday, 60)
    
    # Combine conviction with stabilized trends
    # Adding a small constant to volume correlation for numerical stability
    combined = (trend * conviction) / (vol_damp + 0.1)
    
    # Return ZSCORE to standardize the cross-sectional ranking relative to current pool
    return ZSCORE(combined)