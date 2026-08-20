from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # Mechanism 1: VWAP-to-Close ratio for liquidity-driven trend detection
    # Using EMA for smoothing to minimize signal turnover
    trend_signal = EMA(vwap / close, 20)
    
    # Mechanism 2: Overnight gap reversal component
    # Exploiting mean-reversion of overnight price gaps
    gap_signal = -1 * (open_p - prev_close) / prev_close
    
    # Combine signals and rank cross-sectionally
    # Normalizing with RANK to ensure stability in the cross-section
    combined_factor = RANK(trend_signal) + RANK(gap_signal)
    
    # Return final factor matrix
    return RANK(combined_factor)