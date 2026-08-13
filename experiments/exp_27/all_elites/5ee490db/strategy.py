from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # 1. Microstructure: Gap vs Drift decomposition
    # Capture intraday reversal potential through the interaction of overnight gaps
    # and intraday momentum, which provides a more robust signal than raw returns.
    overnight_gap = (open_p / prev_close) - 1
    intraday_drift = (close / open_p) - 1
    
    # 2. Non-linear interaction
    # Multiply components to capture extreme tail events where both signals agree
    # rather than just averaging them, reducing noise aggregation.
    interaction = overnight_gap * intraday_drift
    
    # 3. Temporal Smoothing
    # Reduced window to 15 to ensure signal decay remains relevant for t+1 execution
    smoothed = EMA(interaction, 15)
    
    # 4. Cross-Sectional Ranking
    # Use RANK to ensure consistency for the beta-neutral projection mechanism,
    # then ZSCORE to standardize the distribution for the long-short book.
    return ZSCORE(RANK(smoothed))