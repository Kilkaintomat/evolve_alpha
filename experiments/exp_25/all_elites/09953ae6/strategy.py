from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, TS_MEAN
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Microstructure component: Inverted Parkinson Volatility / Turnover
    # Parkinson range captures intraday vol; divide by turnover to find liquidity-inefficient vol.
    parkinson = (np.log(high / low) ** 2)
    vol_smooth = SMA_CN(parkinson, 40, 1) # Smoothed to 40 days for medium-term stability
    turnover_smooth = SMA_CN(turnover, 40, 1)
    # Inverted because raw signal showed negative RankIC in backtests
    micro_signal = -1 * (vol_smooth / (turnover_smooth + 1e-9))
    
    # 2. Velocity component: 5-day return momentum
    # Added to break the 0.999 autocorrelation by introducing short-term signal drift
    mom_signal = ret.rolling(5).mean()
    
    # 3. Liquidity overlay: Amihud-style illiquidity penalty
    # Weighting the ranking signal by inverse Amihud (value/abs_ret) to focus on deep, liquid names
    amihud = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liquidity_weight = 1.0 / (amihud + 1e-9)
    
    # Combine: Microstructure trend + short-term momentum, scaled by liquidity
    combined = (micro_signal + 0.5 * mom_signal) * liquidity_weight
    
    # Ranking ensures cross-sectional standardization across 50 names
    return RANK(combined)