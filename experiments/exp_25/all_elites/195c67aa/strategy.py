from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for microstructure decomposition
    # c=close, o=open, h=high, l=low, vwap=volume-weighted price
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure: Decompose into overnight gap and intraday pressure
    # Overnight gap captures opening friction; vwap_pressure captures intraday liquidity imbalances
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Risk-normalization: Parkinson range-based volatility proxy
    # This captures intraday microstructure noise without relying on price trends
    parkinson = np.square(np.log((h + 1e-9) / (l + 1e-9))) / (4 * np.log(2))
    
    # 3. Combine: Identify intraday pressure reversals relative to overnight gaps
    # Scaling by volatility ensures we focus on high-conviction intraday anomalies
    raw_alpha = (vwap_pressure - overnight_gap) / (parkinson + 0.001)

    # 4. Smoothing and cross-sectional rank
    # DECAYLINEAR(20) provides a balance between responsiveness and turnover stabilization
    # RANK ensures signal robustness across the 50-stock cross-section
    smoothed_alpha = DECAYLINEAR(raw_alpha, 20)
    
    return RANK(smoothed_alpha)