from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, turnover, and volume data for feature construction
    adj_close = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Parkinson Volatility: Use High/Low range to capture intraday volatility
    # This helps normalize momentum signals, making them more robust to outliers
    parkinson_vol = (np.log(high) - np.log(low)) ** 2
    vol_norm = EMA(parkinson_vol, 20)
    
    # 2. Volatility-Normalized Momentum
    # Use 5-day returns to capture short-term trend strength normalized by Parkinson range
    ret = adj_close.pct_change(fill_method=None)
    momentum = EMA(ret, 5) / (vol_norm + 1e-9)
    
    # 3. Abnormal Turnover: Institutional liquidity shock proxy
    # Ratio of current turnover to 60-day average highlights significant liquidity events
    avg_turnover = TS_MEAN(turnover, 60)
    abnormal_turnover = turnover / (avg_turnover + 1e-9)
    
    # 4. Integrate signals: Combine normalized momentum and institutional liquidity shock
    # Standardize via ZSCORE to ensure equal contribution from both mechanisms
    combined = ZSCORE(momentum) + ZSCORE(abnormal_turnover)
    
    # 5. Faster smoothing to improve signal response
    # 8-bar EMA reduces lag and addresses the high autocorrelation issue identified in lineage
    signal = EMA(combined, 8)
    
    # Return cross-sectional rank for stable long-only book construction
    return RANK(signal)