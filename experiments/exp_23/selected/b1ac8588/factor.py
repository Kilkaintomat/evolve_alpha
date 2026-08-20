from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, SHIFT, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price, volume, and open data for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure component: VWAP divergence (volume-heavy price pressure)
    micro = (vwap - c) / (c + 1e-6)
    
    # 2. Directional component: turnover-weighted directional count (40-day trend intensity)
    up = (c > prev_c).astype(float) * vol
    dn = (c < prev_c).astype(float) * vol
    trend = TS_MEAN(up, 40) - TS_MEAN(dn, 40)

    # 3. New Mechanism: Overnight gap behavior (Gap vs Intra-day move)
    # Captures mean-reversion or momentum following overnight information
    gap = (o / prev_c) - 1.0
    intra = (c / o) - 1.0
    gap_signal = gap * -1.0 # Simple mean reversion on gaps
    
    # 4. Volatility dampening: Parkinson Range Volatility (High-Low range)
    # Provides a more robust regime-switch scalar than return std
    parkinson = (np.log(h / (l + 1e-9)) ** 2).rolling(20, min_periods=10).mean()
    vol_scale = parkinson + 1e-6
    
    # Combined signal construction:
    # Using a composite of trend, micro-divergence, and overnight gap behavior
    # Weighted for moderate responsiveness and style diversification
    raw_signal = (trend * 0.5 + micro * 0.3 + gap_signal * 0.2)
    
    # Final signal normalization by Parkinson range to stabilize drawdown consistency
    return raw_signal / vol_scale