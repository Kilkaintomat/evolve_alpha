from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    # Use volume-weighted price change as a proxy for buying/selling pressure
    # Price moves on low volume are often noise, high volume on move suggests conviction
    ret = panel['ret'].unstack('secid')
    vol_weighted_ret = ret * v
    
    # Calculate a 20-bar rolling mean of the volume-weighted return
    # This captures the persistence or reversal of price trends conditioned by volume
    # Short window (20) improves responsiveness compared to the previous 60-bar window
    trend_strength = vol_weighted_ret.rolling(20).mean()
    
    # Introduce a momentum-reversal filter: 
    # Strong recent trends that are not supported by volume often reverse
    # We subtract the trend strength to identify potential mean-reversion candidates
    # This acts as a filter against picking names trapped in persistent bearish trends
    alpha = -1.0 * trend_strength
    
    # Smoothing alpha to maintain low turnover and stable rank correlation
    # Using a 10-bar EMA to keep the signal fresh but avoid excessive daily churn
    smoothed_alpha = EMA(alpha, 10)
    
    # Return ZSCORE to normalize cross-sectionally for stable ranking
    return ZSCORE(smoothed_alpha)