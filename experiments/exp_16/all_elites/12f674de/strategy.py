from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic return using 90-bar beta-neutralization
    # Isolates firm-specific performance from index-wide market beta
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Mean-Reversion Signal: Distance from 252-bar moving average
    # Provides a slow-moving, structural mean-reversion signal
    price_ma = EMA(close, 252)
    mean_rev = (close / (price_ma + 1e-12)) - 1.0
    
    # 3. Liquidity/Illiquidity Filter (Amihud)
    # Normalizing via RANK ensures the penalty is robust to spikes in illiquidity
    amihud = (ret.abs() / (val + 1e-12)).rolling(60).mean()
    illiq_penalty = RANK(amihud)
    
    # 4. Volatility Normalization: Scaled by 63-day rolling residual return vol
    # Penalizes unstable, volatile names to favor consistent compounding
    vol_norm = 1.0 / (TS_STD(resid_ret, 63) + 1e-12)
    
    # 5. Composite signal: Combine mean-reversion, idiosyncratic return, and liquidity filter
    # Using multiplicative components to prioritize names with high idiosyncratic conviction
    raw_signal = resid_ret * mean_rev * vol_norm / (illiq_penalty + 1.0)
    
    # 6. Smoothing: Increase EMA window to 252 bars to force low turnover (<10/yr)
    # This enforces the persistent, slow rank profile required for survivor fitness
    smoothed_signal = EMA(raw_signal, 252)
    
    # 7. Final cross-sectional normalization using ZSCORE for better gradient distribution
    return ZSCORE(smoothed_signal)