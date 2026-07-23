from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_STD, DELTA, TS_CORR, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw and adjusted series from wide panel
    adj_close = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    high = panel["high"].unstack("secid")                    # Raw high prices
    low = panel["low"].unstack("secid")                      # Raw low prices
    ret = panel["ret"].unstack("secid")                      # Daily returns
    turn = panel["turnover"].unstack("secid").fillna(0.0)      # Daily turnover ratio
    
    # 2. Volume-Price Agreement (Medium term: 40-day correlation)
    # Captures where price trends are supported by turnover expansions
    vol_price_corr = TS_CORR(ret, turn, 40).fillna(0.0)
    
    # 3. Robust Scale-Invariant Path Quality Component
    # Dividing adj_close by its 80-bar mean removes raw price unit scale effects,
    # and dividing by rolling daily return standard deviation ensures scale-invariance.
    slow_ma = TS_MEAN(adj_close, 80)
    ret_vol = TS_STD(ret, 80).replace(0.0, np.nan)
    normalized_price = adj_close / slow_ma.replace(0.0, np.nan)
    path_quality = (normalized_price - 1.0) / ret_vol
    
    # 4. Parkinson-style Range Overextension Anchor
    # Captures intraday extreme high-low range over the short term (5 days)
    # normalized by trailing volatility to signal overextended exhaustion peaks
    high_low_ratio = LOG(high.replace(0.0, np.nan) / low.replace(0.0, np.nan))
    range_vol = TS_MEAN(high_low_ratio, 5)
    recent_return = DELTA(adj_close, 5)
    reversal_anchor = recent_return / range_vol.replace(0.0, np.nan)
    
    # 5. Combine Trend with Entry Timing via additive Z-scores
    # Strong positive path quality combined with negative short-term overextension (reversal) defines optimal entry
    raw_trend_timing = ZSCORE(path_quality) - ZSCORE(reversal_anchor)
    
    # 6. Additive Interaction of Trend & Volume-Price correlation
    # Leverages Z-scores to prevent signal cancellation in negative regions
    conditioned_signal = ZSCORE(raw_trend_timing) + ZSCORE(vol_price_corr)
    
    # 7. Apply a wide 60-day linear decay smoothing window
    # Slow and smooth ranking (decay 60) keeps signal_turnover_ann ultra-low to survive transaction costs
    factor = DECAYLINEAR(RANK(conditioned_signal), 60)
    
    # Final cross-sectional ranking
    return RANK(factor)