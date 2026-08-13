from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, RANK, DECAYLINEAR, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vectorization
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure friction: Price pressure measured by Close/VWAP deviation
    # Captured as a mean-reversion signal.
    price_pressure = (close / vwap) - 1
    
    # 2. Volatility regime: Parkinson range volatility
    # Normalize by rank to prevent cross-sectional skew.
    log_range = (np.log((high / low).clip(lower=1e-6)) ** 2)
    vol_regime = RANK(log_range.rolling(20).mean())
    
    # 3. Flow-based price impact: Return-volume correlation (20-bar)
    # Identifies persistence in order flow.
    flow = CORR(ret, volume, 20)
    
    # 4. Synthesize raw signal conditioned by vol regime
    # Conditioned on volatility to isolate microstructure alpha from volatility noise.
    raw_signal = (price_pressure * flow) / (vol_regime + 0.1)
    
    # 5. Smoothing with DECAYLINEAR to improve information retention
    # 20-bar decay captures current microstructure dynamics without excessive lag.
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 6. Standardization for book projection consistency
    return ZSCORE(RANK(smoothed))