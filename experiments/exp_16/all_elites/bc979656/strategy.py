from __future__ import annotations
import pandas as pd
from helper import EMA, RANK, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to (begin x secid) for consistent cross-sectional operations
    ret = panel['ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Compute abnormal volume: current volume relative to 126-day average
    # This signals institutional conviction rather than transient noise
    avg_vol = EMA(volume, 126)
    abnormal_vol = volume / (avg_vol + 1e-12)
    rank_vol = RANK(abnormal_vol)
    
    # 2. Compute trend quality: EWM of returns smoothed over 126 days
    # Longer EMA promotes stability and reduces signal turnover
    trend_signal = EMA(ret, 126)
    
    # 3. Volatility weighting to de-prioritize high-vol, unstable names
    # Scaling by 126-bar volatility penalizes erratic price behavior
    vol_adj = TS_STD(ret, 126)
    weighted_trend = trend_signal / (vol_adj + 1e-12)
    
    # 4. Integrate volume conviction with quality trends
    # The interaction favors trends supported by volume surges
    factor = rank_vol * weighted_trend
    
    # 5. Final cross-sectional normalization for top-K harness stability
    # ZSCORE ensures robust ranking across the entire universe
    return ZSCORE(factor)