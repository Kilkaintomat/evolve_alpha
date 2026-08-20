from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    
    # Calculate beta-residual return to isolate stock-specific momentum
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta * mkt
    
    # capture overnight gap signal as (open - prev_close) / prev_close
    gap = (open_p - prev_close) / prev_close
    
    # Combine idiosyncratic momentum (12-day) and gap signal
    # DECAYLINEAR provides smoothing to reduce turnover churn
    momentum = DECAYLINEAR(res_ret, 12)
    signal = momentum + DECAYLINEAR(gap, 5)
    
    # Return Z-scored cross-sectional factor for better differentiation
    return ZSCORE(signal)