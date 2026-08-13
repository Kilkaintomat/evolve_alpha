from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Beta-neutralized idiosyncratic return
    # Use 60-day window to maintain responsiveness to changing regime beta
    beta = REGBETA(ret, mkt_ret, 60)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Normalized Overnight Gap
    # Use ZSCORE to make cross-sectional impact comparable across all names
    gap = (o - c.shift(1)) / (c.shift(1) + 1e-9)
    norm_gap = ZSCORE(gap)
    
    # 3. Microstructure Noise: Volatility Term Structure
    # Ratio of short-term to long-term volatility filters lottery-type volatility spikes
    vol_short = TS_STD(ret, 5)
    vol_long = TS_STD(ret, 60)
    vts = vol_short / (vol_long + 1e-9)
    
    # 4. Additive Signal Integration
    # Combine components additively to prevent runaway multiplicative noise
    # Apply negative weight to VTS to penalize high short-term volatility regimes
    raw_signal = ZSCORE(resid_ret) + norm_gap - ZSCORE(vts)
    
    # 5. Smoothing and Ranking
    # 60-day DECAYLINEAR provides enough persistence to keep turnover manageable
    # while remaining faster than the legacy 90-day window to improve RankIC
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    return RANK(smoothed)