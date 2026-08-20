from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for factor calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized price divergence relative to VWAP
    # Captured as (Close - VWAP) to represent liquidity-driven pressure
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Lead-lag interaction with market returns
    # Using a 3-day market return window to capture faster market-regime shifts
    # and improve RankIC persistence compared to 5-day intervals.
    lagged_mkt = mkt_ret.shift(1).rolling(3).mean()
    pressure_interaction = price_pressure * lagged_mkt

    # 3. Dual-Decay Mechanism
    # Combine a fast-decay component (5-bar) for alpha capture 
    # and a slow-decay component (60-bar) for trend stability.
    # This balances responsiveness with the need for low turnover.
    fast_alpha = DECAYLINEAR(pressure_interaction, 5)
    slow_trend = DECAYLINEAR(pressure_interaction, 60)
    
    # Weighted blend prioritizing trend persistence while allowing fast reaction
    smoothed_alpha = (0.3 * fast_alpha) + (0.7 * slow_trend)

    # 4. Final cross-sectional ranking
    # RANK ensures a robust, distribution-agnostic signal for the long-only book
    # and handles NaNs by preservation in the cross-section.
    return RANK(smoothed_alpha)