from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, ZSCORE, DECAYLINEAR, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic inputs from multi-index panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Amihud Illiquidity proxy (abs_ret / value) 
    # A lower value means high liquidity; rank it so that liquid stocks are favored
    amihud = np.abs(ret) / (val + 1e-9)
    liquidity_score = RANK(-TS_MEAN(amihud, 20))
    
    # 2. Return decomposition: Overnight (Close_prev to Open) vs Intraday (Open to Close)
    # This captures the 'overnight effect' vs price follow-through
    overnight = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    intraday = (c - o) / o
    
    # 3. Momentum: 60-day price trend
    # Extended window reduces noise and style correlation with short-term reversal
    momentum = (c - SHIFT(c, 60)) / SHIFT(c, 60)
    
    # 4. Composite factor construction: combine momentum with liquidity and return legs
    # Use a weighted sum to balance trend following with microstructure efficiency
    raw_signal = (0.6 * momentum) + (0.2 * overnight) + (0.2 * liquidity_score)
    
    # 5. Volatility adjustment: penalize high-volatility names using 20-day rolling std
    # This helps improve the Martin ratio by discouraging volatile name exposure
    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
    vol_scaled_signal = raw_signal * vol_adj
    
    # 6. Smoothing and Cross-sectional normalization
    # DECAYLINEAR(60) reduces turnover; ZSCORE standardizes distributions for ranking
    smoothed_signal = DECAYLINEAR(vol_scaled_signal, 60)
    return ZSCORE(smoothed_signal)