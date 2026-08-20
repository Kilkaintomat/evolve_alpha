from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use adjusted close to ensure scale invariance vs raw prices
    adj = panel['adj_close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Parkinson range volatility: (log(high/low))^2 / (4 * log(2))
    # Provides a more robust estimate of daily volatility than price-dispersion alone
    parkinson = (np.log(high / low) ** 2) / (4 * np.log(2))
    vol_signal = TS_MEAN(parkinson, 20)
    
    # Price-volume divergence: momentum scaled by relative turnover pressure
    # Captured as (current / 5-day mean) * turnover_conviction
    ret_momentum = adj / TS_MEAN(adj, 5)
    turnover_conviction = vol / TS_MEAN(vol, 20)
    divergence = ret_momentum * turnover_conviction
    
    # Macro-conditioning: scale by FX trend to adjust for ruble volatility regimes
    # FX trend is the ratio of current FX to its 30-bar mean
    fx_regime = fx / TS_MEAN(fx, 30)
    
    # Combine microstructure signals with macro-conditioning
    # Using ZSCORE for each component ensures rank-invariance
    # Reversing the sign of vol_signal targets low-volatility anomalies (low-vol = alpha)
    raw_signal = ZSCORE(divergence) - 0.5 * ZSCORE(vol_signal)
    conditioned_signal = raw_signal * fx_regime
    
    # Smooth with EMA to maintain signal persistence while keeping responsiveness
    # A 10-bar window provides a balance between decay and noise reduction
    smoothed = EMA(conditioned_signal, 10)
    
    # Final cross-sectional normalization for robust portfolio ranking
    return ZSCORE(smoothed)