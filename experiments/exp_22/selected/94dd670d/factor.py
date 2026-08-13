from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MAX, TS_MEAN, TS_SUM, SHIFT
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components as wide panels
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    sec = panel['sector'].unstack('secid')
    prev_c = SHIFT(c, 1)
    
    # 1. Structural Momentum: Use a longer window to capture persistent trends
    # (close - 20d max) captures deviation from local peak for structural momentum
    momentum = RANK(c - TS_MAX(c, 20))
    
    # 2. Intraday vs Overnight Decomposition
    # Gap (open vs prior close) vs Intraday (close vs open)
    gap = o - prev_c
    intraday = c - o
    gap_signal = RANK(gap - intraday)
    
    # 3. Liquidity & Volatility Normalization
    # Parkinson range as a robust vol proxy (high/low)
    vol = TS_MEAN(h / l - 1.0, 20)
    # Filter by 40-day mean value to ensure liquidity
    liq = INDNEUTRALIZE(TS_MEAN(v, 40), sec)
    
    # Combine: Scale momentum by gap behavior and divide by vol
    # Add liquidity factor as a secondary rank to favor deep-market names
    factor = (momentum + gap_signal) / (vol + 1e-6) + RANK(liq)
    
    return RANK(factor)