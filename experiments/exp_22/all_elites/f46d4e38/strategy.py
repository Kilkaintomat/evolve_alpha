from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, DECAYLINEAR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Overnight gap component; normalized to capture opening price dynamics.
    gap = (o / c.shift(1)) - 1.0
    
    # 2. Abnormal volume: 20-day window to capture institutional conviction with less noise than 5-day.
    vol_ma = TS_MEAN(v, 20)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    
    # 3. Price position: 20-day window to emphasize trend momentum over day-to-day reversal.
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # 4. Signal: Linear interaction of conviction and trend position to improve signal stability.
    # Using ZSCORE to normalize cross-sectionally for uniform weighting.
    raw_signal = ZSCORE(pos) * ZSCORE(abnormal_vol)
    
    # 5. Volatility dampener: Inverse of rolling High/Low range to reduce risk exposure in volatile names.
    vol_dampener = 1.0 / (TS_MEAN(h / lo, 20))
    
    # 6. Combined signal with gap; inverted for mean-reversion target.
    combined = -1.0 * (0.6 * raw_signal + 0.4 * ZSCORE(gap) * vol_dampener)
    
    # 7. DECAYLINEAR(20) provides sufficient smoothing to keep annual turnover low and rank autocorrelation high.
    return DECAYLINEAR(combined, 20)