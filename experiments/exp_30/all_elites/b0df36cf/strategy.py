from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide frames for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate market-residual return to isolate stock-specific alpha
    # Using a 60-bar window as a balanced lookback for beta estimation
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Calculate overnight gap (previous close to open) 
    # This is a key microstructure signal for mean reversion
    prev_c = SHIFT(c, 1)
    overnight_gap = (o / prev_c) - 1
    
    # Liquidity filter: volume divided by 20-bar median volume
    # This helps identify names with abnormal trading activity
    adv = v.rolling(20).median()
    liquidity_filter = v / (adv + 1e-6)
    
    # Combine the residual momentum signal with the overnight gap reversal
    # Reversing the gap and the residual momentum (if persistent) to capture mean reversion
    # Liquidity filter stabilizes the factor by penalizing illiquid outliers
    alpha = (res_ret - overnight_gap) * liquidity_filter
    
    # Apply a 20-bar DECAYLINEAR to smooth the signal and improve information horizon
    # This balances recency with the turnover regularizer penalty
    smoothed_alpha = DECAYLINEAR(alpha, 20)
    
    # Cross-sectional normalization is essential for the ranking objective
    # to ensure stable signal distribution across the 50 liquid names
    return ZSCORE(smoothed_alpha)