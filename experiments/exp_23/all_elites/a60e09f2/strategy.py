from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core price and volume data
    c = panel['adj_close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Price-VWAP divergence to capture microstructure dislocation
    divergence = (c / v - 1).rolling(20).mean()
    
    # 2. Abnormal volume shock: identifying liquidity influx relative to 60-day mean
    vol_avg = TS_MEAN(vol, 60)
    abnormal_vol = vol / (vol_avg + 1e-9)
    
    # 3. Combine divergence with abnormal volume to filter for informed trading
    raw_signal = divergence * abnormal_vol
    
    # 4. Beta-neutralize the signal to remove market exposure and improve b2_sharpe
    beta = REGBETA(ret, mkt, 252)
    resid_signal = raw_signal - beta.shift(1) * mkt
    
    # 5. Smooth with a 40-day DECAYLINEAR window to balance responsiveness and churn
    smoothed = DECAYLINEAR(resid_signal, 40)
    
    # 6. Cross-sectional ZSCORE to stabilize the ranking for the long-only book
    return ZSCORE(smoothed)