"""Volume-Conditioned Trend Agreement (VCTA) Factor.

Synthesizes slow multi-horizon price trends with volume-price correlation.
Filters out fast-decaying horizons to manage turnover and bypasses pure momentum
cloning by conditioning trend signals on volume-price interaction.
"""
from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, EMA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack essential metrics
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    ret = panel["ret"].unstack("secid")                # Daily returns
    turn = panel["turnover"].unstack("secid")          # Daily turnover ratio
    
    # Volume-price correlation capture: does price move with volume support?
    # Calculated over a medium horizon (40 days) to match execution speed
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # Accumulate signals across robust, slower horizons to minimize turnover
    # We exclude 5 and 10 day horizons to prevent fast churn
    blend = None
    horizons = (40, 80, 160)
    for lag in horizons:
        # Distance of price relative to its rolling average
        price_dist = px / TS_MEAN(px, lag) - 1.0
        
        # Cross-sectional rank of price distance
        dist_rank = RANK(price_dist)
        
        # Add to the running blend
        blend = dist_rank if blend is None else blend + dist_rank
        
    # Average the multi-horizon trend ranks
    trend_signal = blend / float(len(horizons))
    
    # Condition the trend signal on volume-price correlation
    # High volume on up days (positive correlation) validates the structural uptrend
    conditioned_signal = RANK(trend_signal) * RANK(vol_price_corr)
    
    # Apply a 20-day EMA to smooth the rank transitions and suppress high-frequency noise
    factor = EMA(RANK(conditioned_signal), 20)
    
    return factor