from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_SUM, DECAYLINEAR, TS_CORR, LOG, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary fields
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close
    op = panel["open"].unstack("secid")               # Open price
    cl = panel["close"].unstack("secid")              # Raw close price
    high = panel["high"].unstack("secid")              # High price
    low = panel["low"].unstack("secid")                # Low price
    ret = panel["ret"].unstack("secid")                # Asset daily return
    turn = panel["turnover"].unstack("secid")          # Turnover ratio
    
    # 2. Scale-invariant intraday range noise proxy (Parkinson volatility proxy)
    # Log of high/low is scale-invariant and captures short-term extreme range
    range_noise = LOG(high / low.replace(0.0, np.nan)).fillna(0.0)
    
    # 3. Path Quality Blend (Multi-horizon trend normalized by scale-invariant range noise)
    # Blends 21, 40, and 63 days to capture stable trend persistence
    horizons = (21, 40, 63)
    path_quality_blend = None
    
    for lag in horizons:
        # Cumulative return over the period
        cum_ret = px / px.shift(lag) - 1.0
        # Cumulative range noise over the period
        cum_range = TS_SUM(range_noise, lag)
        # Path quality: rewards stable price paths with minimal noise
        path_quality = cum_ret / (cum_range + 1e-5)
        # Standardize cross-sectionally
        pq_z = ZSCORE(path_quality)
        path_quality_blend = pq_z if path_quality_blend is None else path_quality_blend + pq_z
        
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # 4. Institutional flow proxy (Overnight vs. Intraday gap ratio)
    overnight_ret = op / cl.shift(1).replace(0.0, np.nan) - 1.0
    intraday_ret = cl / op.replace(0.0, np.nan) - 1.0
    gap_ratio = TS_MEAN(overnight_ret, 21) / (TS_MEAN(LOG(1.0 + intraday_ret.abs()), 21) + 1e-5)
    
    # 5. Volume-Price agreement (40-day correlation)
    vol_price_corr = TS_CORR(ret, turn, 40)
    
    # 6. Microstructure Reversal Anchor
    # Normalizing 5-day price changes by scale-invariant 5-day range noise
    short_vol = TS_MEAN(range_noise, 5)
    reversal_anchor = DELTA(px, 5) / (short_vol + 1e-5)
    
    # 7. Additive-multiplicative signal construction
    # Trend quality is scaled by institutional flows, confirmed by volume, and stabilized by reversing short-term overextensions
    conditioned_signal = (
        ZSCORE(avg_path_quality) * ZSCORE(gap_ratio).clip(-3.0, 3.0)
        + ZSCORE(vol_price_corr)
        - ZSCORE(reversal_anchor)
    )
    
    # 8. Slower 60-day Linear Decay smoothing to minimize turnover and penalty costs
    # Redundant RANK is removed from inner loop to maintain raw signal distribution quality
    factor = DECAYLINEAR(conditioned_signal, 60)
    
    # 9. Return final ranking
    return RANK(factor)