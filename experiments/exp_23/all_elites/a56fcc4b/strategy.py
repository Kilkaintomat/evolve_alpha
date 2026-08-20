from __future__ import annotations
import pandas as pd
from helper import TS_MIN, TS_MAX, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data for range-based calculations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate range position: (close - low) / (high - low)
    # Adding a small epsilon to denominator to maintain numerical stability
    range_denom = (TS_MAX(h, 30) - TS_MIN(lo, 30))
    rpos = (c - TS_MIN(lo, 30)) / (range_denom + 1e-9)
    
    # Weight by volume to favor liquid high-conviction moves
    # Use rank-based volume to normalize across different market caps
    vol_w = RANK(v)
    weighted_signal = rpos * vol_w
    
    # Apply 20-day linear decay to reduce high turnover and increase signal persistence
    smoothed_signal = DECAYLINEAR(weighted_signal, 20)
    
    # Regime filter: adjust signal based on 60-day USDRUB trend.
    # Captures macro-sensitivity and helps stabilize performance during currency shifts.
    fx_trend = (fx / fx.shift(60)) - 1
    return smoothed_signal * (1.0 + RANK(fx_trend))