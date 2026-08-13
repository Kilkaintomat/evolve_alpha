from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and turnover to compute Amihud liquidity ratio
    # Amihud = abs(returns) / value, measuring price impact per ruble volume
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate raw Amihud illiquidity
    # Replace small values to prevent division instability
    amihud = ret.abs() / (value + 1e-6)
    
    # Use a 60-bar EMA to smooth the liquidity signal and reduce daily churn
    # This captures the persistent microstructure friction rather than daily noise
    smoothed_amihud = EMA(amihud, 60)
    
    # Return the negated signal: higher liquidity (lower Amihud) often predicts
    # better future performance due to lower transaction costs/information efficiency.
    # Using negative sign to align with expected return signals.
    return -smoothed_amihud