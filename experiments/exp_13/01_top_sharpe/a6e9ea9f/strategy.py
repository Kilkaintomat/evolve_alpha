from __future__ import annotations

import pandas as pd
from helper import RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Using volume-weighted average price (vwap) instead of raw adj_close to incorporate volume-price dynamics
    px = panel["vwap"].unstack("secid")
    
    # Incorporating liquidity support (daily turnover) to condition the trend
    turnover = panel["turnover"].unstack("secid")
    
    blend = None
    # Omit fast-decaying horizons (5, 10, 20) to suppress noisy signal turnover
    # Retain stable horizons (50, 100, 200) for structural trend agreement
    horizons = (50, 100, 200)
    
    for lag in horizons:
        # Distance from the rolling average price
        price_dist = px / TS_MEAN(px, lag) - 1.0
        
        # Condition the trend strength with rolling average turnover (liquidity support)
        liquidity_support = TS_MEAN(turnover, lag)
        conditioned_signal = price_dist * liquidity_support
        
        # Cross-sectional rank of the conditioned signal
        sig = RANK(conditioned_signal)
        
        # Equal-weighted blend across the selected stable horizons
        blend = sig if blend is None else blend + sig

    # Average the blended ranks
    raw_factor = blend / float(len(horizons))
    
    # Apply a persistent smoothing filter (EMA 40) on the resulting ranks to ensure low annual turnover
    smoothed_factor = EMA(raw_factor, 40)
    
    return RANK(smoothed_factor)