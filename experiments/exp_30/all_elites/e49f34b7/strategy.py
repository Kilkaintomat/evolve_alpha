from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # Price-VWAP deviation captures microstructure inefficiency
    # Using 120-bar DECAYLINEAR to enforce persistence and reduce churn
    pv_deviation = (c / vwap.replace(0, 1e-6)) - 1.0
    
    # Overnight gap feature captures structural liquidity patterns
    # This provides a distinct alpha signal from momentum
    overnight_gap = (o / prev_c.replace(0, 1e-6)) - 1.0
    
    # Combine signals: reversal of price-vwap deviation and overnight gap
    # The negative signs capture mean-reversion tendencies
    raw_signal = -1.0 * (pv_deviation + overnight_gap)
    
    # Apply 120-bar decay to stabilize the ranking and reduce annual turnover
    # This addresses the high turnover penalty observed in prior iterations
    smoothed_signal = DECAYLINEAR(raw_signal, 120)
    
    # Final cross-sectional ZSCORE ensures uniform weight distribution
    # and centers the factor per bar, improving the book's stability
    return ZSCORE(smoothed_signal)