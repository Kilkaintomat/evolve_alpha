from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data into wide format for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw return
    ret = (adj_close / SHIFT(adj_close, 1)) - 1
    
    # Neutralize market risk to isolate idiosyncratic return (alpha)
    # Using a 50-bar window as a balanced lookback for beta estimation
    beta = REGBETA(ret, mkt_ret, 50)
    beta_shifted = SHIFT(beta, 1)
    residual = ret - beta_shifted * mkt_ret
    
    # Apply exponential smoothing to the residual to reduce noise impact
    # A span of 10 matches the daily frequency requirement
    smoothed_residual = EMA(residual, 10)
    
    # Apply cross-sectional RANK to standardize the factor distribution across the universe
    # This prevents extreme outliers from dominating the signal
    return RANK(smoothed_residual)