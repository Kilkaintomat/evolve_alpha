from __future__ import annotations
import pandas as pd
from helper import REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate idiosyncratic return by neutralizing against market beta
    # Using a 250-bar lookback for robust beta estimation
    beta = REGBETA(ret, mkt_ret, 250)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # Amihud-based liquidity proxy: absolute returns per ruble of turnover
    # Adding small constant to prevent division by zero in low-liquidity bars
    amihud = resid_ret.abs() / (value + 1e-6)
    
    # Applying DECAYLINEAR for temporal smoothing to reduce noise and churn
    # This stabilizes the ranking and targets longer-term microstructure persistence
    smooth_amihud = DECAYLINEAR(amihud, 20)
    
    # Negating the smooth Amihud signal: lower friction (higher liquidity) 
    # is generally preferred for price efficiency and transaction cost reduction
    return -smooth_amihud