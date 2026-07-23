from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, TS_MEAN, TS_SUM, EMA, TS_CORR, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack the core inputs needed for calculation
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    high = panel["high"].unstack("secid")              # Raw daily high
    low = panel["low"].unstack("secid")                # Raw daily low
    ret = panel["ret"].unstack("secid")                # Daily total returns
    turn = panel["turnover"].unstack("secid")          # Turnover ratio (volume / shares outstanding)
    
    # Calculate raw Parkinson-like range metric as high/low ratio
    # This measures intra-day volatility/noise envelope
    range_noise = LOG(high / low)
    
    # We utilize multiple slow horizons to capture persistent shifts
    horizons = (40, 80, 160)
    path_quality_blend = None
    
    for lag in horizons:
        # Simple return over the horizon
        cum_ret = px / px.shift(lag) - 1.0
        
        # Cumulative intra-day range over the same horizon (path length)
        cum_range = TS_SUM(range_noise, lag)
        
        # Path quality score: reward high return achieved with low intra-day noise/volatility
        path_quality = cum_ret / (cum_range + 1e-5)
        
        # Cross-sectional rank of this path quality
        pq_rank = RANK(path_quality)
        
        # Blend results across horizons
        path_quality_blend = pq_rank if path_quality_blend is None else path_quality_blend + pq_rank
        
    # Average the path quality ranks across horizons
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # Compute medium-term volume-price correlation to ensure volume support
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # Combine the stabilized path quality trend with the volume-price correlation
    conditioned_signal = RANK(avg_path_quality) * RANK(vol_price_corr)
    
    # Apply a 20-day EMA to smooth out trade transitions, keeping turnover low
    factor = EMA(RANK(conditioned_signal), 20)
    
    return factor