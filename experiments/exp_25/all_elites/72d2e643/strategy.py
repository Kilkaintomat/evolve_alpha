from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, ZSCORE, RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Microstructure signal: VWAP-to-close deviation
    # Captures intraday price pressure and friction. Standardizing via ZSCORE
    # ensures cross-sectional consistency regardless of nominal price.
    pressure = ZSCORE((vwap - c) / c)
    
    # 2. Volume-conditioned alpha: scale pressure by relative liquidity
    # High-pressure events on low turnover are often noise; scaling by
    # turnover volume highlights high-conviction market activity.
    vol_norm = vol / EMA(vol, 60)
    signal_core = pressure * vol_norm
    
    # 3. Multi-horizon momentum/reversal capture:
    # We aggregate 1-day, 5-day, and 21-day decay patterns to create
    # a robust signal that respects both short-term mean reversion and
    # medium-term trends.
    s1 = DECAYLINEAR(signal_core, 1)
    s5 = DECAYLINEAR(signal_core, 5)
    s21 = DECAYLINEAR(signal_core, 21)
    
    # Weighted combination to enforce persistence and reduce churn
    combined = 0.2 * s1 + 0.3 * s5 + 0.5 * s21
    
    # 4. Final rank to ensure reliable cross-sectional ordering for the book
    # RANK is robust to outliers and prevents excessive position churn.
    return RANK(combined)