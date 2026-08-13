from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for broad cross-sectional calculations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure component: Overnight gap (Open/Prev Close)
    # Captures overnight sentiment independent of the daily trend
    gap = (o / SHIFT(c, 1)) - 1.0
    
    # 2. Volatility regime scaling: Using Parkinson-lite range (high/low)
    # Normalized by 60-day trend to identify regimes of high/low price dispersion
    intra_range = (h - l) / c
    vol_regime = TS_MEAN(intra_range, 60)
    
    # 3. Amihud Illiquidity Proxy with smoother 60-day lookback
    # Scales the price impact of trading across the liquid and illiquid stocks
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-9), 60)
    
    # 4. Mean-reversion component: Deviation from 60-day rolling mean
    # Longer lookback (60) reduces sensitivity compared to the 20-day baseline
    price_dev = (c / TS_MEAN(c, 60)) - 1.0
    
    # 5. Composite Alpha Construction
    # We subtract normalized liquidity risk and apply a volatility dampener
    # The gap return adds a fast-moving microstructure signal component
    # All components are Z-scored to ensure equal cross-sectional impact
    raw_signal = (price_dev - ZSCORE(amihud)) + (gap * 0.5)
    
    # 6. Apply volatility-based damping to the final composite
    # High-vol regimes dampen the signal to prevent over-trading in noise
    final_signal = raw_signal / (1.0 + ZSCORE(vol_regime))
    
    # 7. Final cross-sectional ranking
    # RANK ensures a stable, uniform distribution of weights across the 50-name universe
    return RANK(final_signal)