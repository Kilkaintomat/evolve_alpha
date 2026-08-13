from __future__ import annotations
import pandas as pd
from helper import TS_CORR, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary data fields for cross-sectional operations
    high = panel["high"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    close = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    
    # Component 1: Price-Volume interaction (GTJA#62 mechanism) to capture liquidity-based pressure
    # Increased window to 21 to reduce noise and signal churn
    pv_corr = -1 * TS_CORR(high, RANK(volume), 21)
    
    # Component 2: VWAP pressure (Close vs VWAP) to capture intraday deviation from fair value
    # Normalized by vwap to treat as a relative momentum/reversal hybrid
    vwap_pressure = (close / vwap) - 1
    
    # Combine components with equal weight, then smooth with DECAYLINEAR to improve stability
    # This reduces turnover regularizer impact compared to the original IMAX10
    combined_signal = pv_corr + vwap_pressure
    return DECAYLINEAR(combined_signal, 21)