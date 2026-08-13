from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Microstructure friction: Improved Corwin-Schultz proxy using 20-day median for stability
    # Median is less sensitive to extreme daily price oscillations than max
    spread_proxy = (h / lo).rolling(window=20).median()
    
    # Abnormal volume: Normalize volume shocks using Z-score of log-volume
    # This ensures consistency across liquid and illiquid stocks
    log_v = np.log(v + 1e-6)
    abnormal_vol = ZSCORE(log_v - EMA(log_v, 20))
    
    # Capture relationship between liquidity friction and volume shocks
    # Interaction between these components often reveals institutional positioning
    raw_signal = TS_CORR(RANK(spread_proxy), RANK(abnormal_vol), 20)
    
    # Use 20-day EMA to smooth signal and minimize turnover costs
    # Consistent with the objective of reducing churn and increasing RankICIR
    final_factor = EMA(raw_signal, 20)
    
    return final_factor