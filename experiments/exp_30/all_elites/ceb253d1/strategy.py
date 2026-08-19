from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components from the wide panel
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    
    # Calculate a 60-bar momentum signal using volatility-scaled returns
    # ZSCORE standardizes the cross-section to improve rank separation
    momentum = ZSCORE(c / c.shift(60) - 1.0)
    
    # Calculate an Amihud-style liquidity metric (absolute return / volume)
    # A lower Amihud score indicates higher liquidity, so we invert it for the ranking
    amihud = abs(r) / (v.replace(0, 1e-6))
    liquidity = -ZSCORE(TS_MEAN(amihud, 20))
    
    # Combine momentum and liquidity to create a hybrid alpha factor
    # This balances structural trend following with liquidity-based quality filtering
    factor = 0.7 * momentum + 0.3 * liquidity
    
    # Ensure the factor is returned as a wide dataframe with normalized ranks
    return ZSCORE(factor)