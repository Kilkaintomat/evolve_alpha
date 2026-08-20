from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Intraday microstructure pressure: divergence from the volume-weighted average
    # This captures short-term mean-reversion or momentum in execution flow
    pressure = (close / vwap) - 1.0
    
    # Normalize pressure by rolling volatility to ensure signal stability in different regimes
    # 20-day window provides a robust baseline for recent volatility
    vol = TS_STD(pressure, 20)
    norm_pressure = pressure / (vol + 1e-9)
    
    # Apply EMA smoothing to the signal to filter out high-frequency noise
    # This directly addresses the excessive turnover identified in the lineage
    smoothed_signal = EMA(norm_pressure, 10)
    
    # Final cross-sectional ranking defines the long-only strategy
    # ZSCORE ensures stable input distribution for the ranking engine
    return RANK(ZSCORE(smoothed_signal))