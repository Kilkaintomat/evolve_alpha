from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = SHIFT(c, 1)
    prev_c = SHIFT(c, 20)
    v = panel['turnover'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Microstructure signal decomposition
    # Momentum: 20-day price trend
    trend = c - prev_c
    # Intraday: price change during the day
    intraday = c - o
    # Overnight: gap between close and open
    overnight = o - c_prev

    # 2. Risk-adjusted liquidity weighting
    # Use RANK to keep turnover impact bounded and stable across the cross-section
    liq_weight = RANK(v)
    
    # 3. Composite Signal Construction
    # Combine components with liquidity weighting to prioritize high-liquidity names
    # Add overnight component to diversify away from intraday-only momentum
    raw_signal = (trend * 0.5 + intraday * 0.3 + overnight * 0.2) * liq_weight
    
    # 4. Volatility Weighting
    # Penalize high-volatility names to improve risk-adjusted performance and Martin ratio
    vol_adj = 1.0 / (TS_STD(r, 20) + 1e-9)
    vol_weighted_signal = raw_signal * vol_adj
    
    # 5. Smoothing and Standardization
    # DECAYLINEAR (30) provides a balance between information density and churn
    smoothed = DECAYLINEAR(vol_weighted_signal, 30)
    
    # Return RANK to ensure cross-sectional robustness
    return RANK(smoothed)