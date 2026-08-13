from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_MEAN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Pressure: capture VWAP deviation
    # Normalizing by price to get unit-independent pressure
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Volume-Price Interaction: Identify institutional accumulation/distribution
    # Use 60-day decay to match the lower turnover requirement
    vp_corr = DECAYLINEAR(CORR(ret, tv, 60), 60)

    # 3. Liquidity Exhaustion Filter: Only act when volume is abnormal
    # This prevents small-cap liquidity traps from bloating the signal
    avg_tv = TS_MEAN(tv, 20)
    vol_surge = (tv / (avg_tv + 1e-9))
    
    # Combine pressure with volume correlation, modulated by volume surges
    # We use RANK to ensure cross-sectional robustness
    raw_signal = RANK(pressure) * RANK(vp_corr) * RANK(vol_surge)

    # 4. Long-Horizon Smoothing
    # Using 60-day decay to reduce annual signal turnover and keep autocorr high
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Final Cross-Sectional ZSCORE
    # Standardize to maintain stability for the long-only book
    return ZSCORE(smoothed)