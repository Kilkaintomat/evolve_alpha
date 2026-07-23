from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_STD, DELTA, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract adjusted metrics to avoid split/dividend inconsistency
    adj_close = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    ret = panel["ret"].unstack("secid")                      # Daily asset total returns
    turn = panel["turnover"].unstack("secid").fillna(0.0)      # Daily turnover ratio
    
    # 2. Volume-Price agreement component (Medium term: 40-day correlation)
    # Measures if price moves are supported by turnover expansions
    vol_price_corr = TS_CORR(ret, turn, 40).fillna(0.0)
    
    # 3. Path Quality Component on adjusted prices
    # Compares current adjusted price against its rolling 80-bar mean normalized by volatility
    slow_ma = TS_MEAN(adj_close, 80)
    slow_vol = TS_STD(adj_close, 80)
    path_quality = (adj_close - slow_ma) / (slow_vol + 1e-8)
    
    # 4. Short-term Reversal Anchor on adjusted prices (5-day overextension)
    # Normalizing by rolling high-frequency volatility captures short-term stretch
    reversal_anchor = DELTA(adj_close, 5) / (TS_STD(adj_close, 5) + 1e-8)
    
    # 5. Combine Trend with Entry Timing via additive Z-scores
    # We add the path quality trend to the inverse of the reversal anchor
    raw_trend_timing = ZSCORE(path_quality) - ZSCORE(reversal_anchor)
    
    # 6. Additive Interaction of Trend & Volume-Price Correlation
    # Replaced product-of-ranks with an additive Z-score blend to prevent signal cancellation in negative regions
    conditioned_signal = ZSCORE(raw_trend_timing) + ZSCORE(vol_price_corr)
    
    # 7. Apply a wide 50-day linear decay smoothing window
    # This protects the signal from excess turnover and ensures signal_turnover_ann remains ultra-low
    factor = DECAYLINEAR(RANK(conditioned_signal), 50)
    
    return factor