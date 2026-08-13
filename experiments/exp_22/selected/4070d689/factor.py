from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_STD, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity friction, which often predicts short-term reversal or inefficiency.
    spread_proxy = (np.log(h / l))**2
    liquidity_signal = EMA(spread_proxy, 5)
    
    # 2. Momentum: 30-day lookback to improve reactivity and reduce inertia
    # 30 days is a sweet spot between long-term momentum and noisy short-term reversal.
    ret = c.pct_change(fill_method=None)
    mom = EMA(ret, 30)
    
    # 3. Volatility Scaling: Dampen signals in high-volatility environments
    # Standardizing by rolling volatility prevents high-beta junk from dominating the rank.
    vol = TS_STD(ret, 30)
    scaled_mom = mom / (vol + 1e-9)
    
    # 4. Interaction & Normalization: Rank-based interaction
    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
    # Using ZSCORE ensures the signal is cross-sectionally stable and comparable.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
    
    # 5. Smoothing: Balanced decay to reduce signal churn (turnover reduction)
    # Matches the 30-day signal horizon while significantly reducing daily rank changes.
    final_factor = EMA(raw_signal, 20)
    
    return final_factor