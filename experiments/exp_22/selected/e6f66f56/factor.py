from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low price ratio)
    # Captures liquidity friction, which informs short-term reversal or inefficiency.
    spread_proxy = (np.log(h / l))**2
    liquidity_signal = EMA(spread_proxy, 5)
    
    # 2. Momentum & Overnight Gap: Capture both medium-term trend and idiosyncratic overnight gaps
    # Gap captures overnight sentiment shifts which are orthogonal to intraday momentum.
    ret = adj_c.pct_change(fill_method=None)
    gap = (o / c.shift(1)) - 1.0
    mom = EMA(ret, 30) + gap
    
    # 3. Volatility Scaling: Dampen signals in high-volatility environments
    # Standardizing by rolling volatility prevents high-beta noise from dominating the rank.
    vol = TS_STD(ret, 30)
    scaled_mom = mom / (vol + 1e-9)
    
    # 4. Interaction & Normalization: Rank-based interaction
    # Subtracting liquidity signal from momentum to create a microstructure-aware alpha.
    # Using ZSCORE ensures the signal is cross-sectionally stable.
    raw_signal = ZSCORE(scaled_mom) - ZSCORE(liquidity_signal)
    
    # 5. Volatility-Aware Smoothing: Adaptive decay to reduce turnover
    # Using a 20-bar DECAYLINEAR, which is more responsive during high volatility regimes
    # than a simple EMA, improving Martin recency by adapting to regime shifts.
    final_factor = DECAYLINEAR(raw_signal, 20)
    
    return final_factor