from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, WMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vectorization within constraints
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure friction: Price pressure via Close/VWAP deviation
    # Captured as mean-reversion signal, more effective for residual alpha.
    price_pressure = (close / vwap) - 1.0
    
    # 2. Volatility regime: Parkinson range volatility (20-bar rolling mean)
    # Normalized to penalize high-volatility, low-alpha names.
    log_range = (np.log((high / low).clip(lower=1e-6)) ** 2)
    vol_regime = log_range.rolling(20).mean()
    
    # 3. Flow-based price impact: Return-volume correlation (60-bar window)
    # Identifies persistence in order flow and institutional conviction.
    flow_conviction = CORR(ret, volume, 60)
    
    # 4. Synthesize raw alpha with volatility penalty
    # Conditioned to isolate microstructure alpha from high-volatility noise.
    raw_signal = (price_pressure * flow_conviction) / (1.0 + vol_regime)
    
    # 5. Temporal Smoothing: 126-bar WMA to match block-based fitness metric
    # Reduces turnover penalty and stabilizes beta-neutral projection.
    smoothed = WMA_CN(raw_signal, 126)
    
    # 6. Final normalization for cross-sectional ranking stability
    # ZSCORE/RANK ensures stable output for the beta-neutral projection engine.
    return ZSCORE(RANK(smoothed))