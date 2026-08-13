from __future__ import annotations
import pandas as pd
from helper import SHIFT, RANK, TS_STD, ZSCORE
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary price and volume components for microstructure signal
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate volume-weighted price anomaly: relative difference between close and VWAP
    # This captures liquidity pressure as price deviates from the volume-weighted average
    price_vwap_diff = (close - vwap) / (vwap + 1e-9)
    
    # Smooth the divergence using a 10-day SMA to reduce noise
    signal = SMA_CN(price_vwap_diff, 10, 2)
    
    # Normalize by trailing volatility to stabilize dispersion across the cross-section
    # This helps mitigate the impact of regimes with different volatility profiles
    vol = TS_STD(close.pct_change(fill_method=None), 20)
    z_signal = signal / (vol + 1e-9)
    
    # Final return of rank-transformed volatility-scaled signal to ensure a robust cross-sectional distribution
    return ZSCORE(z_signal)