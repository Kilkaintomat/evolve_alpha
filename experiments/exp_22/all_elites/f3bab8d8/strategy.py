from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting fundamental price data for multi-component signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)  # Previous close for gap analysis

    # 1. Component: Overnight Gap (Open/Close-1) - captures microstructure inefficiencies
    gap = (o / prev_c) - 1.0
    
    # 2. Component: Corwin-Schultz liquidity proxy (High/Low ratio)
    # Captures spread-based liquidity risk as a structural anomaly
    hl_ratio = (np.log(h / l) ** 2)
    
    # 3. Component: Price Range Position (Close relative to High/Low)
    # Captures intraday mean-reversion pressure
    pos = (c - l) / ((h - l) + 1e-6)
    
    # Combining components with ZSCORE to ensure equal cross-sectional impact
    # Subtracting HL ratio targets liquidity-constrained underperformance
    # Adding GAP targets overnight information diffusion
    raw_signal = ZSCORE(gap) - ZSCORE(hl_ratio) + ZSCORE(pos)
    
    # Smoothing the signal to balance turnover and information decay
    # Using EMA(20) to maintain responsiveness while reducing noise
    return ZSCORE(EMA(raw_signal, 20))