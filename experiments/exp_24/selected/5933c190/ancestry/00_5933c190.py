from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Execution Pressure (Close vs VWAP)
    # Captures immediate feedback from intraday order flow pressure.
    pressure = (c - vw) / (c + 1e-9)
    
    # 2. Relative Liquidity: Log-transformed volume ratio 
    # Log transform dampens extreme liquidity spikes that cause noise-driven signal turnover.
    vol_rel = np.log1p(v / v.rolling(60).median())
    
    # 3. Raw Alpha: Cross-sectional interaction of pressure and liquidity
    # Signal strength is conditioned by active volume participation.
    raw_signal = pressure * vol_rel
    
    # 4. Market Neutralization: Remove systemic market beta
    # Residualizing returns relative to market is done via REGBETA on the input returns.
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt
    
    # Combine the microstructure alpha with the residual return signal
    # This captures both execution noise and fundamental idiosyncratic momentum.
    combined_signal = raw_signal + RANK(res_ret)
    
    # 5. Smoothing: Faster DECAYLINEAR (8-bar) reduces churn while keeping signal relevance.
    # Shortening the window improves reaction speed to microstructure anomalies.
    smoothed_signal = DECAYLINEAR(combined_signal, 8)
    
    # Return final ranking: cross-sectional ordering captures alpha.
    return RANK(smoothed_signal)