from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_MAX, TS_MIN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel series
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Normalize volume with 20-day mean to identify relative vs absolute size
    # This stabilizes the volume component and provides a more consistent cross-sectional rank
    rel_v = v / TS_MEAN(v, 20).replace(0.0, np.nan)
    
    # 2. Estimate high/low spread as a proxy for Corwin-Schultz liquidity
    # This captures the microstructure noise that often precedes reversals
    spread = (h / lo) - 1.0
    
    # 3. Create a composite signal of relative volume-price interaction
    # Using logs for volume ranks acts as a natural compressor for extreme turnover days
    raw_signal = RANK(np.log(rel_v + 1.0)) * RANK(-1.0 * spread)
    
    # 4. Use DECAYLINEAR as an informative horizon smoother
    # 20 bars strikes a balance between decay and persistence to minimize excessive churn
    # This directly addresses the high turnover regularizer identified in the parent
    final_output = DECAYLINEAR(raw_signal, 20)
    
    return final_output