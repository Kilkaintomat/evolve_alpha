from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume for microstructure analysis
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Range Oscillator (stochastic-like relative positioning)
    # Normalizes price within a 30-day range to capture short-term mean reversion
    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)

    # 2. VWAP-Close Divergence (Microstructure Friction)
    # Captures institutional accumulation/distribution pressure distinct from volume
    micro_friction = (c / (vwap + 1e-9)) - 1
    
    # 3. Volatility Scalar and Convergence
    # Dampens the signal in high-volatility regimes to improve RankIC stability
    vol = TS_STD(ret, 20)
    
    # Combine oscillator with microstructure friction and scale by volatility
    # The interaction captures mean-reversion with flow conditioning
    raw_signal = (oscillator + micro_friction) / (vol + 1e-8)

    # 4. Volatility-Adjusted Smoothing and Cross-Sectional Ranking
    # Replaced 60-day EMA with DECAYLINEAR to prioritize recent informative signal
    # This addresses the poor Martin recency by being more responsive to recent trend shifts
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # RANK ensures market-neutrality and well-behaved cross-sectional distribution
    return RANK(smoothed)