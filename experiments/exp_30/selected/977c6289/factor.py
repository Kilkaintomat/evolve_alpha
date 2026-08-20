from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic price and volume data
    o = panel['open'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Overnight gap factor: identifies short-term reversal from opening gaps
    # The gap relative to previous close helps capture overnight sentiment anomalies
    gap = (o - prev_c) / prev_c
    
    # 2. Intraday pressure: close vs vwap deviation
    # High deviation implies intraday price dislocation that often mean-reverts
    # We normalize by a 20-bar rolling volatility to keep signal sensitivity consistent
    vol = TS_STD(c, 20)
    pressure = (c - vwap) / (c * vol + 1e-9)
    
    # 3. Combine signals with a focus on mean reversion (negative correlation)
    # We aggregate over a 5-bar window to balance signal persistence and turnover
    # This combination focuses on microstructure frictions rather than long-term trends
    factor = -0.5 * TS_MEAN(gap, 5) - 0.5 * TS_MEAN(pressure, 5)
    
    return factor