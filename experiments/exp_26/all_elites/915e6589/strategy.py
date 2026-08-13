from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract required fields for microstructure and price-volume interplay
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP-Close divergence: capture intraday microstructure pressure
    # A positive divergence suggest sell-side pressure towards close
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Volume-weighted signal conditioning: focus on 'informed' trading
    # Use EMA to dampen noise while preserving signal directionality
    # We use a 20-day decay for the volume-weighted return component
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    
    # 3. Combine microstructure pressure with volume-weighted return trend
    # Normalizing via EMA of absolute pressure to create a z-score like feature
    # This creates a mean-reverting signal conditioned on liquidity flow
    factor = -pressure + vw_ret
    
    # Final signal decay for stability, preventing excessive daily churn
    return EMA(factor, 5)