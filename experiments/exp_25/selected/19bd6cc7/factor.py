from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data fields for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Calculate Amihud liquidity impact measure: |return| / turnover_value
    # This measures the price impact per unit of volume, capturing microstructure friction.
    # Using 1e-9 to avoid division by zero.
    amihud = np.abs(ret) / (value + 1e-9)
    
    # 2. Smooth the liquidity signal to reduce sensitivity to extreme daily price shocks
    # and to lower rank churn, which is critical for reducing turnover costs.
    smoothed_amihud = EMA(amihud, 20)
    
    # 3. Cross-sectional ranking ensures robustness against outliers and ensures
    # the factor is naturally beta-neutralized in its cross-sectional ordering.
    # We invert the rank because higher liquidity friction (Amihud) typically precedes
    # mean reversion or lower subsequent performance in liquid assets.
    return -RANK(smoothed_amihud)