from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, RSQUARE_T, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market/pricing data for cross-sectional processing
    # Using adj_close to avoid split artifacts in trend calculations
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Volume-weighted price trend: replace transient microstructure friction with a more stable signal
    # Longer smoothing (120 days) targets lower signal turnover and higher rank autocorrelation
    price_trend = DECAYLINEAR(c, 120)
    vol_flow = DECAYLINEAR(v, 120)
    v_weighted_momentum = price_trend * (vol_flow / TS_MEAN(vol_flow, 60))
    
    # 2. Path quality filter: ensure signal is ranked based on consistent price behavior
    # RSQUARE_T measures the goodness-of-fit to a linear trend over 20 days
    path_quality = RSQUARE_T(c, 20)
    
    # 3. Combine momentum signal with path quality filter
    # This conditioning rejects noisy price segments that previously contributed to drawdowns
    raw_signal = v_weighted_momentum * path_quality
    
    # 4. Final cross-sectional ranking
    # Cross-sectional ranking ensures we focus on relative performance, satisfying the long-only harness needs
    return RANK(raw_signal)