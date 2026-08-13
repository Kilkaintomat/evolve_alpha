from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, TS_STD, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and volume data components
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # 1. Microstructure: VWAP Deviation as an inefficiency proxy
    # Deviation from VWAP captures intraday price pressure effectively
    vwap_spread = (vw - c) / (c + 1e-8)
    
    # 2. Liquidity: Log-transformed volume-weighted normalization
    # Log-scaling reduces skew from extreme volume spikes for better robustness
    turnover_ratio = np.log1p(vol / TS_MEAN(vol, 60))
    signal = vwap_spread * turnover_ratio

    # 3. Dynamic Scaling: Parkinson range (high/low) to capture volatility risk
    # More robust than return-based standard deviation for microstructure scaling
    parkinson = (np.log(h / (l + 1e-8))**2).rolling(20).mean()
    signal_adj = signal / (np.sqrt(parkinson) + 1e-8)

    # 4. Mean Reversion: 63-day window (quarterly) to capture drift anomalies
    # Longer lookback window reduces signal churn and improves consistency
    mean_rev = (signal_adj - signal_adj.rolling(63).mean())

    # 5. Smoothing: Apply 60-day EMA to control turnover regularizer impact
    # Ensures the signal remains persistent for the long-only book requirements
    smoothed_signal = EMA(mean_rev, 60)

    # 6. Neutralization: Use RANK for robust cross-sectional ordering
    # Ensures top 50 names are ranked stably, minimizing outlier impact in the book
    return RANK(smoothed_signal)