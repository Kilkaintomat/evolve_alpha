from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to memory-efficient wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # High deviation relative to liquidity often precedes reversion
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Daily Range Normalization (Intraday Microstructure Volatility)
    # Normalizing pressure by range captures conviction in the divergence
    # (h-l+1e-9) acts as a volatility-based microstructure regime gate
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Anomaly Construction
    # Use RANK to keep influence bounded; signal now targets microstructure
    # exhaustion rather than price trends, reducing style overlap.
    raw_signal = RANK(vol_norm_pressure)

    # 4. Persistence Enforcement (Decay window reduced to 30)
    # 30 bars is sufficient to retain signal signal-to-noise without the 
    # extreme inertia seen in 120-bar smoothing.
    smoothed = DECAYLINEAR(raw_signal, 30)

    # Final cross-sectional normalization for stable execution
    return ZSCORE(smoothed)