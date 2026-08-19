from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure pressure: VWAP vs Close deviation (normalized)
    # Measures if the current close is exhausted relative to the average execution price
    vwap_pressure = ZSCORE(c - vwap)
    
    # 2. Overnight gap component: capturing the return from previous close to current open
    # Overnight gaps often contain information that is overreacted to at the open
    overnight_gap = (o - prev_c) / prev_c
    
    # 3. Combine signals: reversal of the gap plus VWAP pressure
    # We use a weighted sum to ensure neither component dominates the turnover penalty
    # The signal is Z-scored to maintain cross-sectional consistency
    raw_alpha = -0.5 * ZSCORE(overnight_gap) + 0.5 * vwap_pressure
    
    # 4. Final smoothing to reduce high signal churn (turnover reduction)
    # Using a short-term EWMA to dampen noise while preserving signal orientation
    return raw_alpha.ewm(span=5, adjust=False).mean()