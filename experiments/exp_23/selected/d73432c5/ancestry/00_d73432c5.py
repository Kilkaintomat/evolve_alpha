from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, DECAYLINEAR, SHIFT, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Capture overnight sentiment using the gap between open and previous close
    # This is a distinct alpha source from intraday mean reversion
    overnight_gap = o - SHIFT(c, 1)
    
    # Parkinson range volatility: measures high/low range to capture intraday friction
    # Using natural log of (high/low)^2 as a proxy for volatility
    parkinson_vol = LOG(h / (l + 1e-9)) ** 2
    
    # Combine the gap signal with a microstructure-based volatility constraint
    # Normalizing by log-transformed parkinson range stabilizes the signal
    raw_signal = overnight_gap / (parkinson_vol + 1e-9)
    
    # Apply linear decay to the signal to enforce persistence and reduce unnecessary churn
    # A 20-bar window balances signal responsiveness with turnover reduction
    smoothed_factor = DECAYLINEAR(raw_signal, 20)
    
    # Return the final factor to be ranked
    return smoothed_factor