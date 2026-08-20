from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, TS_MEAN, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to create wide matrices indexed by (begin, secid)
    close = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate residual returns using a stable annual window (252 bars)
    # Residuals effectively pull alpha out of the market-correlation space
    ret = close.pct_change()
    beta = REGBETA(ret, mkt_ret, 252)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Multi-day structure: 22-bar cumulative residual momentum
    # Provides a longer information horizon than 1-day signals
    momentum = residual_ret.rolling(22).sum()
    
    # Microstructure: 5-day smoothed price pressure relative to VWAP
    # Captures institutional execution impact not fully explained by market beta
    pressure = EMA(vwap / close - 1, 5)
    
    # Blend momentum and pressure to create a robust structural alpha
    # Using RANK ensures the combination is robust to varying scales
    raw_signal = RANK(momentum) + RANK(pressure)
    
    # Apply DECAYLINEAR smoothing to reduce turnover and increase signal persistence
    # 40-bar decay follows an linear weighting to prioritize newer, but stable information
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # Final cross-sectional normalization to ensure the factor remains stationarity
    # for the beta-neutral projection process
    return ZSCORE(smoothed_signal)