from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, ZSCORE, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional alignment
    adj_c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Beta-neutralize returns to focus on idiosyncratic performance
    # Using 126-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 126)
    res_ret = ret - (beta.shift(1) * mkt)
    
    # 2. Construct cumulative residual momentum
    # Capture persistence of idiosyncratic price trends
    mom = res_ret.rolling(60).sum()
    
    # 3. Liquidity filter: abnormal volume
    # Normalize volume by rolling mean to focus only on significant trading activity
    avg_vol = TS_MEAN(vol, 60)
    abnormal_vol = (vol - avg_vol) / (TS_STD(vol, 60) + 1e-9)
    
    # 4. Integrate momentum with volume dynamics
    # Volume validates the conviction behind the momentum trend
    raw_signal = mom * ZSCORE(abnormal_vol)
    
    # 5. Smooth the signal to reduce annual turnover
    # DECAYLINEAR(60) enforces a persistent horizon suitable for T+1 execution
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final ranking across the cross-section
    # RANK output ensures compatibility with the long-only selection harness
    return RANK(smoothed_signal)