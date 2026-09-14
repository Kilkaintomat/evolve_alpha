from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for vectorized operations
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Use a 30-bar stochastic window to balance between responsiveness and noise reduction
    denom = TS_MAX(h, 30) - TS_MIN(lo, 30) + 1e-12
    stoch = (c - TS_MIN(lo, 30)) / denom
    
    # Volume intensity filter to gauge trading conviction
    vol_rel = v / (TS_MEAN(v, 30) + 1e-12)
    
    # Add a short-term mean-reversion component using return correlation to reduce style correlation
    reversal = TS_CORR(ret, v, 10)
    
    # Combine the oscillator with conviction and reversal components
    raw_signal = (stoch * vol_rel) + reversal
    
    # Final cross-sectional normalization to ensure stable signal distribution across names
    return ZSCORE(raw_signal)