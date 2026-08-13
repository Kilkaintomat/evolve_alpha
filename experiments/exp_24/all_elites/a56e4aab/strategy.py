from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for microstructure analysis
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Overnight gap: measures structural drift between close and next open
    gap = (open_p / close_prev) - 1
    
    # 2. Intraday pressure: (Close - VWAP) / Close captures execution aggression
    # Normalizing by log(turnover) scales the pressure by relative liquidity activity
    pressure = (close - vwap) / close
    turnover = panel['turnover'].unstack('secid')
    norm_pressure = pressure * LOG(turnover + 1.0)
    
    # 3. Combine signals: integrate pressure and gap with volume scaling
    # The reversal of this combined signal captures microstructure exhaustion
    raw_signal = -(norm_pressure + gap)
    
    # 4. Smoothing: use a 60-day EMA to provide persistence and reduce turnover cost
    # EMA with adjust=False ensures stability in historical lookbacks
    smoothed_signal = EMA(raw_signal, 60)
    
    # 5. Final output: Rank across the cross-section
    return RANK(smoothed_signal)