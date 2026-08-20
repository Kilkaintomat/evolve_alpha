from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Overnight micro-gap component
    gap = (o / c_prev) - 1.0
    # Use rank to standardize gap impact
    gap_rank = RANK(gap)

    # 2. Volume normalization using median to reduce outlier sensitivity
    # Using a 60-bar rolling window for median
    vol_med = v.rolling(60).median()
    vol_norm = v / vol_med.replace(0.0, np.nan)
    v_factor = SIGNEDPOWER(vol_norm, 0.5)

    # 3. Channel momentum component (normalized position)
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng

    # 4. Combine components: interaction between channel position and volume
    # Window 10 provides a balance between reactivity and stability
    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + gap_rank

    # 5. Volatility-adaptive normalization using ranking instead of raw Parkinson range
    # This prevents extreme volatility outliers from drowning the signal
    vol_rank = RANK(TS_MAX(h, 20) - TS_MIN(lo, 20))
    
    # Final signal smoothed with DECAYLINEAR to reduce turnover
    # Regularizer penalty is reduced by lower signal churn
    return DECAYLINEAR(RANK(alpha) / (vol_rank + 0.1), 5)