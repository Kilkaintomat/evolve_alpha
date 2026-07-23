from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, ZSCORE, TS_MEAN, TS_SUM, DECAYLINEAR, TS_CORR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price, volume, and return fields
    px = panel["adj_close"].unstack("secid")          # Split-adjusted close prices
    op = panel["open"].unstack("secid")               # Raw open prices
    cl = panel["close"].unstack("secid")              # Raw close prices
    high = panel["high"].unstack("secid")             # Daily high prices
    low = panel["low"].unstack("secid")               # Daily low prices
    ret = panel["ret"].unstack("secid")               # Daily returns
    turn = panel["turnover"].unstack("secid")         # Daily turnover ratio
    
    # 2. Measure intraday range noise to scale path volatility scale-invariantly
    range_noise = LOG(high / low.replace(0.0, np.nan)).fillna(0.0)
    
    # 3. Calculate multi-scale path quality (40, 60, 80 days)
    # Replaced 160-day lag with a responsive 60-day window to boost signal recency
    horizons = (40, 60, 80)
    path_quality_blend = None
    
    for lag in horizons:
        # Multi-day cumulative returns
        cum_ret = px / px.shift(lag).replace(0.0, np.nan) - 1.0
        
        # Accumulated daily range (price path length)
        cum_range = TS_SUM(range_noise, lag)
        
        # Path quality: rewards directional trends with low internal variance
        path_quality = cum_ret / (cum_range + 1e-5)
        
        # Normalize path metrics cross-sectionally
        pq_zscore = ZSCORE(path_quality)
        
        # Additive combination of multi-horizon trend qualities
        path_quality_blend = pq_zscore if path_quality_blend is None else path_quality_blend + pq_zscore
        
    avg_path_quality = path_quality_blend / float(len(horizons))
    
    # 4. Decompose returns into overnight and intraday elements
    overnight_ret = op / cl.shift(1).replace(0.0, np.nan) - 1.0
    intraday_ret = cl / op.replace(0.0, np.nan) - 1.0
    
    # Smooth components independently over 40 days to capture persistent institutional flow
    overnight_smooth = TS_MEAN(overnight_ret, 40)
    intraday_smooth = TS_MEAN(LOG(1.0 + intraday_ret.abs()), 40)
    
    # Normalize components cross-sectionally BEFORE dividing to prevent outlier dominance
    gap_ratio = ZSCORE(overnight_smooth) / (ZSCORE(intraday_smooth).abs() + 1e-5)
    
    # 5. Long-term volume-price correlation representing demand validation (80 days)
    vol_price_corr = TS_CORR(ret, turn, 80)
    
    # 6. Combined signal logic: path quality scaled by normalized gap ratio plus volume verification
    conditioned_signal = ZSCORE(avg_path_quality) * ZSCORE(gap_ratio).clip(-3.0, 3.0) + ZSCORE(vol_price_corr)
    
    # 7. Slow linear decay smoothing (80 days) applied to cross-sectional ranks
    # Ranking before decay and lengthening the window to 80 days suppresses annual turnover
    smoothed_signal = DECAYLINEAR(RANK(conditioned_signal), 80)
    
    # Final cross-sectional ranking
    return RANK(smoothed_signal)