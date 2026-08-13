from __future__ import annotations
import pandas as pd
from helper import EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to perform cross-sectional calculations per security
    open_p = panel["open"].unstack("secid")
    close_p = panel["close"].unstack("secid")
    prev_close = SHIFT(close_p, 1) # Shifted close to capture the overnight gap
    volume = panel["volume"].unstack("secid")
    
    # Calculate gap return normalized by recent activity
    # This captures overnight sentiment shifts relative to daily volume pressure
    gap = (open_p - prev_close) / prev_close
    
    # Use volume to weight the impact of the gap
    # High volume gaps are more informative of structural shifts than thin gaps
    volume_norm = volume / EMA(volume, 20) # Normalize volume to gauge relative intensity
    
    # Signal is the decay-weighted gap pressure
    # Using EMA(5) to keep the signal fast yet smooth enough to reduce turnover
    signal = EMA(gap * volume_norm, 5)
    
    return signal