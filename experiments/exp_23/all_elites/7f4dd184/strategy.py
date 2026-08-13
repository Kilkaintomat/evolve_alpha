from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['adj_close'].shift(1).unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # 1. Overnight Sentiment: captures gap behavior which often reverses during the day
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 2. Intra-day Microstructure: VWAP-close deviation indicates liquidity-informed exhaustion
    # Normalize by price to make deviation scale-invariant
    micro = (vw - c) / (c + 1e-9)
    
    # 3. Relative Volume: identifies high-conviction moves
    # Simple rolling mean of volume as liquidity proxy
    vol_avg = v.rolling(20, min_periods=10).mean()
    vol_ratio = v / (vol_avg + 1e-9)
    
    # 4. Composite signal: Combine gap, microstructure deviation, and liquidity
    # Invert gap because overnight gaps often mean-revert
    combined = -1 * gap + (micro * vol_ratio)
    
    # 5. Smoothing and Stabilization
    # DECAYLINEAR-60 reduces turnover and improves RankIC horizon
    smoothed = DECAYLINEAR(combined, 60)
    
    # 6. Neutralization: Use ZSCORE for cross-sectional robustness
    # This reduces style crowding compared to raw value multiplication
    return ZSCORE(smoothed)