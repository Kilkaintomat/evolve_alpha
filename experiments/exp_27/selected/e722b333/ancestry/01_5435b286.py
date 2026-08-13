from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Intraday VWAP pressure
    # Captures liquidity imbalance; faster and more responsive than return correlation
    vwap_pressure = (close / vwap) - 1
    
    # 2. Volume-weighted price trend
    # Captures liquidity-backed price pressure, filtering out low-volume noise.
    # Rolling mean volume dampens day-to-day spikes.
    vol_ma = volume.rolling(20).mean()
    price_trend = close.pct_change() * vol_ma
    
    # 3. Volatility scaling: normalize to prevent high-vol junk dominating the rank
    # Use 60-day window to capture stable regime volatility.
    vol_norm = TS_STD(close, 60) + 1e-9
    raw_signal = (vwap_pressure + price_trend) / vol_norm
    
    # 4. Temporal smoothing
    # DECAYLINEAR (60 bars) significantly reduces turnover (target < 10x)
    # and improves signal persistence for the t+1 execution lag.
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 5. Cross-sectional stabilization
    # ZSCORE ensures a standard normal distribution, which is optimal for the 
    # cross-sectional beta-neutral projection mechanism.
    return ZSCORE(smoothed)