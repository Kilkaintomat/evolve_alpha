from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_CORR, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and indicators for signal construction
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Residualize open price and volume against market return to isolate alpha
    # Using 252-day window for stable beta estimation
    o_res = o - REGBETA(o, mkt, 252) * mkt
    v_res = v - REGBETA(v, mkt, 252) * mkt
    
    # Calculate 40-day correlation of residualized open/volume to capture slow-moving
    # price-volume trends while reducing high-frequency churn
    corr_sig = TS_CORR(o_res, v_res, 40)
    
    # Calculate Amihud liquidity ratio: illiquidity proxy to filter low-confidence regimes
    # Filter: daily return magnitude / turnover value
    amihud = abs(ret) / (val + 1e-6)
    
    # Combine: Inverse of correlation signal penalized by illiquidity
    # High correlation + high illiquidity is often a noise-sensitive cross-section
    factor = -1.0 * corr_sig / (1.0 + amihud)
    
    # Return cross-sectional rank to maintain neutral exposure and standardized signal
    return RANK(factor)