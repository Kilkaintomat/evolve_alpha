from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, RANK, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields for cross-sectional analysis
    h = panel['high'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Trend component: Aroon-style recency of the high (20-bar window for faster responsiveness)
    trend_signal = IMAX(h, 20) / 20
    
    # 2. Microstructure component: Mean-reversion based on price deviation from VWAP
    # Stocks significantly above VWAP are expected to mean-revert
    micro_signal = -1.0 * (c / v.replace(0.0, np.nan))
    
    # 3. Volatility scaling: dampen signal in high-volatility, lower-quality regimes
    vol_scale = 1.0 / (TS_STD(ret, 20) + 1e-6)
    
    # Combine signals with rank weighting for cross-sectional robustness
    raw_signal = RANK(trend_signal) + RANK(micro_signal)
    scaled_signal = raw_signal * vol_scale
    
    # Final cross-sectional normalization to ensure stable Ranking
    return SCALE(scaled_signal)