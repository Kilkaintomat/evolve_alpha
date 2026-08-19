from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and open to compute intraday and overnight components
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    
    # Calculate overnight gap (previous close to open) and intraday return (open to current close)
    # These components capture distinct microstructure and behavioral anomalies
    prev_c = SHIFT(adj_c, 1)
    overnight_ret = (open_p - prev_c) / prev_c
    intraday_ret = (adj_c - open_p) / open_p
    
    # Combine components with a trend-following bias; overnight momentum often reverts while
    # intraday momentum tends to persist in liquid names.
    # We use a 60-bar window for persistence and apply decay to reduce turnover.
    combined_signal = (0.3 * overnight_ret) + (0.7 * intraday_ret)
    
    # Apply decaying linear average to smooth the signal and reduce churn, 
    # addressing the high turnover observed in previous iterations.
    smoothed_signal = DECAYLINEAR(combined_signal, 60)
    
    # Cross-sectional ZSCORE ensures the factor is relative and well-distributed
    # across the 50-name liquid universe, avoiding binary classification issues.
    return ZSCORE(smoothed_signal)