from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Price pressure relative to VWAP
    price_pressure = (close / vwap) - 1
    
    # 2. Overnight Gap: Structural micro-drift component
    # Captured as the return from previous close to current open
    gap = (open_p / close.shift(1)) - 1
    
    # 3. Volatility Normalization: Parkinson range volatility
    # Smooth range to normalize pressure by realized intraday volatility
    log_range = (np.log((high / low).clip(lower=1e-6)) ** 2)
    vol_regime = EMA(log_range, 20).pow(0.5) + 1e-6
    
    # 4. Composite signal generation
    # Interaction of microstructure pressure, flow, and overnight gap
    # Normalized by vol_regime for cross-sectional consistency
    flow = CORR(ret, volume, 20)
    raw_signal = (price_pressure * flow / vol_regime) + gap
    
    # 5. Smoothing: 60-bar EMA to stabilize ranks and reduce turnover
    # Targets the turnover penalty of ~0.231 by reducing churn
    smoothed = EMA(raw_signal, 60)
    
    # 6. Standardization for beta-neutral projection
    # Final ranking across names per bar
    return ZSCORE(RANK(smoothed))