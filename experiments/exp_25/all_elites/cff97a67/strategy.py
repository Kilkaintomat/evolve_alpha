from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for liquidity imbalances; use small epsilon to prevent division by zero
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Overnight gap: (Open - PrevClose) / PrevClose
    # Captures overnight news and positioning risk; crucial for alpha outside core market hours
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 3. Volatility adjustment factor: 1 / TS_STD(ret, 20)
    # Normalizes signal across assets to penalize high-volatility, noisy regimes
    vol_adj = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # Normalize components cross-sectionally to ensure equal contribution to signal power
    z_pressure = ZSCORE(pressure)
    z_gap = ZSCORE(gap)
    
    # 4. Combine components and apply volatility scaling
    # Scaling by vol_adj stabilizes the signal across different asset profiles
    combined = (z_pressure + z_gap) * vol_adj
    
    # 5. Smooth using DECAYLINEAR to reduce noise and enhance persistence
    # Increased window to 60 bars to lower signal turnover and improve rank autocorrelation
    smoothed = DECAYLINEAR(combined, 60)
    
    # Final ranking for cross-sectional signal generation
    return RANK(smoothed)