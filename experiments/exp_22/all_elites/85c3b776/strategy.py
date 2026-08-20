from __future__ import annotations
import pandas as pd
from helper import IMAX, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # 1. Recency signal: normalize IMAX position against window
    # This captures how recently the peak occurred, normalized by horizon
    recency = IMAX(h, 20) / 20
    
    # 2. Liquidity signal: VWAP pressure (Close relative to VWAP)
    # Captures intraday exhaustion or accumulation pressure
    vwap_pressure = (c - v) / c
    
    # 3. Volatility normalization: adjust recency by High-Low range
    # High range implies more noise; lower range implies tighter consolidation
    range_val = h - l
    vol_adj = RANK(recency) / (RANK(range_val.rolling(20).mean()) + 1e-6)
    
    # 4. Composite signal creation
    # Combine recency, vwap pressure and vol-adj ranking
    raw_signal = vol_adj + RANK(vwap_pressure)
    
    # 5. Temporal smoothing to reduce turnover regularizer impact
    # DECAYLINEAR forces past signal values to influence the current rank
    return DECAYLINEAR(raw_signal, 10)