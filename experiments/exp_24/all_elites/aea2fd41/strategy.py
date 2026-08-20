from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract liquidity and pricing data for microstructure analysis
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # Calculate microstructure divergence: relative pressure against volume-weighted benchmarks
    # Using log-ratio ensures scale invariance and symmetric distribution
    divergence = (close - vwap) / (close + 1e-9)
    
    # Compute abnormal turnover volatility using Parkinson range (High-Low) as proxy for latent vol
    # Normalize by 10-day rolling mean to isolate regime-specific volatility shocks
    parkinson = (high / (low + 1e-9)).apply(lambda x: x**2)
    vol_norm = TS_MEAN(parkinson, 10)
    
    # Generate alpha: capture mean-reversion of divergence scaled by trailing volatility
    # Signals are naturally mean-reverting and less sticky than simple SMA momentum
    alpha = -divergence / (vol_norm + 1e-9)
    
    # Apply a 5-day smoothing to reduce signal chatter without inducing the high autocorrelation of long-window SMAs
    return TS_MEAN(alpha, 5)