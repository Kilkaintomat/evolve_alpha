"""Volume-Conditioned Trend Agreement (VCTA).

Synthesizes multi-horizon trend agreement with volume support dynamics. 
Measures trend alignment across intermediate and long horizons, conditioned on 
whether volume spikes on positive trend days, smoothed to minimize turnover.
"""
from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, EMA, TS_CORR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields
    px = panel["adj_close"].unstack("secid")             # Adjusted price for trend measurement
    ret = panel["ret"].unstack("secid")                 # Daily return for correlation
    vol = panel["volume"].unstack("secid")              # Daily share volume as a liquidity indicator
    
    # Volume trend support: positive correlation between return and volume indicates healthy momentum
    # We use a 40-day window to capture stable volume-price regimes
    vol_support = TS_CORR(ret, vol, 40)
    
    blend = None
    horizons = (20, 50, 100, 200)                       # Focus on slow, stable horizons to prevent high turnover
    
    for lag in horizons:
        # Distance from moving average
        ma = TS_MEAN(px, lag)
        dist = px / ma - 1.0
        
        # Condition the trend distance by volume support: trends with rising volume on up-days are stronger
        conditioned_signal = dist * vol_support
        
        # Rank cross-sectionally for scale independence
        sig = RANK(conditioned_signal)
        blend = sig if blend is None else blend + sig
    
    # Average the ranks across the 4 horizons
    raw_signal = blend / len(horizons)
    
    # Apply EMA smoothing to control signal turnover and capture persistent regimes
    factor = EMA(raw_signal, 15)
    
    return factor