from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA, DECAYLINEAR, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    prev_c = c.shift(1)
    
    # Intraday momentum component: 1-day overnight gap relative to yesterday's close
    # This captures overnight sentiment drift, a distinct alpha source from channel momentum
    gap = (o - prev_c) / prev_c
    
    # Channel momentum component: normalized position in the 20-day high-low range
    # Range scaling (TS_MAX-TS_MIN) provides a normalized position in recent price action
    rng = (TS_MAX(h, 20) - TS_MIN(lo, 20)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 20)) / rng
    
    # Volume pressure: relative abnormal volume with signed power scaling
    # SIGNEDPOWER(..., 0.5) dampens extreme volume spikes which often cause erratic signal turnover
    vol_norm = v / EMA(v, 60)
    v_factor = SIGNEDPOWER(vol_norm, 0.5)
    
    # Combine components: correlation of channel position vs abnormal volume, augmented by gap
    # Window 10 provides a balance between responsiveness and stability
    alpha = -1.0 * TS_CORR(RANK(pos), RANK(v_factor), 10) + RANK(gap)
    
    # Smoothing the signal with DECAYLINEAR to lower transaction costs
    # This reduces signal turnover while preserving the directional alpha captured above
    smoothed_alpha = DECAYLINEAR(alpha, 10)
    
    # Scaling by Parkinson volatility (high-low range volatility) to improve risk-adjusted consistency
    # Parkinson range is a more stable volatility estimator for intraday-sensitive strategies
    parkinson_vol = (TS_MAX(h, 20) - TS_MIN(lo, 20)) / c
    return smoothed_alpha / parkinson_vol.replace(0.0, np.nan)