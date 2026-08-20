from __future__ import annotations
import pandas as pd
from helper import TS_SUM, SHIFT, TS_STD, ZSCORE
from seed_pools.ops import GREATER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary components for signal construction
    c = panel["close"].unstack("secid")
    vw = panel["vwap"].unstack("secid")
    
    # 1. VWAP-Pressure measure: Close relative to VWAP
    # Measures intraday price-volume absorption intensity.
    # Using 1e-12 as epsilon to avoid division by zero.
    pressure = (c / (vw + 1e-12)) - 1.0
    
    # 2. Volatility normalization: adjust pressure by 60-day trailing standard deviation
    # Dampens signal impact of high-volatility names that distort beta-neutral books.
    vol = TS_STD(pressure, 60)
    norm_pressure = pressure / (vol + 1e-12)
    
    # 3. Momentum component: RSI-style relative strength on price change
    # Captures trend persistence; blended slow (60d) and fast (20d) signals.
    dc = c - SHIFT(c, 1)
    rsi_60 = (TS_SUM(GREATER(dc, 0.0), 60) - TS_SUM(GREATER(-dc, 0.0), 60)) / (TS_SUM(dc.abs(), 60) + 1e-12)
    rsi_20 = (TS_SUM(GREATER(dc, 0.0), 20) - TS_SUM(GREATER(-dc, 0.0), 20)) / (TS_SUM(dc.abs(), 20) + 1e-12)
    
    # 4. Integrate signals: Combine pressure and dual-window RSI
    # Ranking the final aggregate across cross-section to enforce beta-neutrality.
    combined = 0.5 * ZSCORE(norm_pressure) + 0.3 * rsi_60 + 0.2 * rsi_20
    
    # Return the final rank-ordered factor
    return combined