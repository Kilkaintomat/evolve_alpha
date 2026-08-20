from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure friction proxy: Corwin-Schultz variant using 20-day median
    # High values indicate wider spreads/liquidity risk
    spread = (h / lo).rolling(window=20, min_periods=10).median()
    
    # 2. Abnormal volume: Z-score of log volume to normalize shocks
    log_vol = np.log(val + 1.0)
    abnormal_vol = ZSCORE(log_vol)
    
    # 3. Volatility scaling factor to reduce over-betting on high-volatility names
    ret = c.pct_change(fill_method=None)
    vol = TS_STD(ret, 20)
    
    # Combine features: spread (friction) and vol-scaled abnormal volume
    # We inverse spread because higher frictions often signal mean-reversion
    raw_signal = RANK(1.0 / (spread + 1e-9)) * RANK(abnormal_vol)
    
    # Normalize by volatility to prioritize lower-risk alpha sources
    vol_scaled_signal = raw_signal / (vol + 1e-9)
    
    # 4. Apply 20-bar EMA to reduce signal turnover and improve RankICIR
    # This balances responsiveness with the need for low annual turnover
    final_factor = EMA(vol_scaled_signal, 20)
    
    return final_factor