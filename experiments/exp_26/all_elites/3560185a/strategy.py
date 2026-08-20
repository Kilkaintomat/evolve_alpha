from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_CORR, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: Volume-Price Conviction (60d correlation)
    # Captures flow persistence more effectively than simple reversal
    conviction = TS_CORR(ret, val, 60)
    
    # 2. Intraday Pressure: Price divergence from VWAP
    # Measures mean-reversion potential based on microstructure friction
    pressure = -(close - vwap) / (close + 1e-9)
    
    # 3. Dynamic Volatility Scaling (Parkinson range)
    # Reduces sensitivity to high-volatility, noisy regimes
    vol_scale = 1.0 / (np.log(high / (low + 1e-9)).rolling(20).mean() + 1e-9)
    
    # 4. Composite Alpha generation
    # Combine microstructure components with volume weightings
    raw_signal = (0.6 * ZSCORE(conviction) + 0.4 * ZSCORE(pressure)) * vol_scale
    
    # 5. Signal Persistence
    # Using DECAYLINEAR(20) to balance signal decay and turnover costs
    # Faster decay (20d vs 60d) improves signal recency response
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional rank for B2 projection
    return RANK(smoothed)