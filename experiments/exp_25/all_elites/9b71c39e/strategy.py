from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, TS_MIN, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Liquidity-weighted price momentum: Normalize price relative to 60-bar range
    # This captures mean reversion tendencies within established trading channels
    # Range normalization stabilizes the factor across volatility regimes
    min_l = TS_MIN(l, 60)
    max_h = TS_MAX(h, 60)
    range_val = (max_h - min_l + 1e-9)
    rel_pos = (c - min_l) / range_val
    
    # 2. Abnormal Volume: Liquid flow intensity
    # Institutional interest is often characterized by persistent volume anomalies
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 3. Multi-factor synthesis
    # Combine normalized price position with abnormal volume
    # Use RANKing to handle outliers and maintain robust cross-sectional distributions
    raw_alpha = RANK(rel_pos) * RANK(abnormal_vol)
    
    # 4. Long-horizon smoothing for turnover control
    # 250-bar decay drastically reduces turnover, targeting the <10x threshold
    # Longer memory targets slow-moving structural alpha over transient signal noise
    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
    
    # 5. Final output as cross-sectional ranking
    # Return the ranking to drive the long-only selection book
    return RANK(smoothed_alpha)