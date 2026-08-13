from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz-style liquidity friction proxy
    # Captured via High/Low range; longer window smoothing (252) reduces noise
    spread_proxy = EMA(np.log(high / (low + 1e-8))**2, 252)
    
    # 2. Residual Momentum with longer persistence window to reduce turnover
    # Using EMA(252) to match the trend-following horizon and suppress short-term churn
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 252)
    
    # 3. Abnormal Volume (RelVol) to identify shifts in liquidity interest
    # Normalized by 60-bar EMA to ensure relative comparison
    rel_vol = volume / (EMA(volume, 60) + 1e-6)
    
    # 4. Composite Alpha: Rank components individually for cross-sectional stability
    # Combinations of momentum and liquidity friction (spread_proxy)
    raw_signal = (RANK(momentum) * RANK(rel_vol)) - RANK(spread_proxy)
    
    # 5. Volatility-Based Regime Scaling
    # Parkinson proxy smoothed to 252 to act as a long-term volatility dampener
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_norm = EMA(parkinson, 252)
    scaled_signal = raw_signal / (np.sqrt(vol_norm) + 1e-6)
    
    # 6. Final cross-sectional normalization ensures robust ordering
    return ZSCORE(scaled_signal)