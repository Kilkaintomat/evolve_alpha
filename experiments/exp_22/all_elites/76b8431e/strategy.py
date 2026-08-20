from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure signal: VWAP deviation captures execution pressure
    # (close - vwap) / vwap is a standard pressure proxy
    vwap_dev = (c - vw) / vw.replace(0.0, np.nan)
    
    # 2. Beta-neutralization to improve capture of residual returns
    # Estimate beta over a 252-day window and remove market exposure
    beta = REGBETA(ret, mkt, 252)
    residual_return = ret - beta.shift(1) * mkt
    
    # 3. Combine microstructure signal with residual momentum
    # Rank the signal to enforce cross-sectional distribution
    raw_signal = RANK(vwap_dev) + RANK(residual_return)
    
    # 4. EMA smoothing (5-day) to maintain agility while moderating noise
    # Shorter window reduces autocorrelation vs previous 10-day DECAYLINEAR
    final_factor = EMA(raw_signal, 5)
    
    return final_factor