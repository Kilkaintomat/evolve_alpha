from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure anomaly detection
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate overnight gap component (open relative to previous close)
    gap = (o / c.shift(1)) - 1.0
    
    # Use abnormal volume to identify institutional liquidity shocks; window reduced to 8 for responsiveness
    vol_ma = TS_MEAN(v, 8)
    abnormal_vol = v / vol_ma.replace(0.0, np.nan)
    
    # Normalized price channel with 8-day window for transient trend capture
    rng = (TS_MAX(h, 8) - TS_MIN(lo, 8)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 8)) / rng
    
    # Capture microstructure alpha using 8-day correlation
    signal = TS_CORR(RANK(pos), RANK(abnormal_vol), 8)
    
    # Calculate dynamic weight for gap based on inverse trailing volatility
    # This prevents the gap component from dominating when market volatility is high
    ret = c.pct_change()
    vol_inv = 1.0 / (TS_STD(ret, 20) + 1e-6)
    gap_weight = RANK(vol_inv) * 0.4 # Scale the contribution
    
    # Combine price-position and abnormal volume via correlation
    # Mix with gap component using dynamic volatility-based weights
    combined = -1.0 * ((1.0 - gap_weight) * signal + gap_weight * RANK(gap))
    
    # Apply DECAYLINEAR smoothing to reduce transaction costs while keeping reactivity
    return DECAYLINEAR(combined, 5)