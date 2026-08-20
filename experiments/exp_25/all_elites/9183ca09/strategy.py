from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, TS_CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data for microstructure decomposition
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent intraday liquidity-driven mean-reversion pressure
    intraday_pressure = (c - vwap) / (c + 1e-9)

    # 2. Decomposition: Overnight gap capture (Close_t-1 to Open_t)
    # Provides a distinct behavioral signal separate from intraday activity
    overnight_gap = (o - c_prev) / (c_prev + 1e-9)

    # 3. Directional Conviction: Volume-Return correlation (20-day)
    # Identifies if price moves are supported by higher trading conviction
    conviction = TS_CORR(ret, v, 20)

    # 4. Integrated Signal Construction
    # Combine intraday pressure with gaps, scaled by directional conviction
    # This forces the signal to prioritize high-conviction directional moves
    raw_signal = (intraday_pressure + overnight_gap) * conviction

    # 5. Persistence Enforcement: 30-bar EMA to improve responsiveness
    # Reduced from 60 bars to capture faster microstructure shifts while maintaining T+1 feasibility
    smoothed_alpha = EMA(raw_signal, 30)

    # 6. Final cross-sectional ranking
    # Normalizes the distribution for a stable selection book
    return RANK(smoothed_alpha)