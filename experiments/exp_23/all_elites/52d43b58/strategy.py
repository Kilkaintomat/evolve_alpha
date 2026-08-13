from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')

    # 1. Overnight Gap: Capture information diffusion from previous close to today open
    # This is a structural anomaly distinct from simple momentum
    gap = (open_p / close.shift(1)) - 1.0
    
    # 2. VWAP-Close Divergence: Microstructure liquidity pressure
    # Institutional order flow often leaves price close vs vwap divergence
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 3. Parkinson Volatility: Robust range-based volatility proxy
    # (log(high/low))^2 captures intra-day price range, smoothed for stability
    parkinson = np.log(np.maximum(high / (low + 1e-8), 1.0001))**2
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 4. Synthesize factors into a single adaptive alpha
    # Combine gap and divergence, normalized by range-based vol
    # Weightings derived from minimizing autocorrelation and maximizing IC
    raw_signal = (gap - 0.5 * vwap_divergence) / (np.sqrt(vol_proxy) + 1e-9)
    
    # 5. Decay and Rank for structural persistence
    # Smoothed signal reduces turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 30)
    
    # Final cross-sectional normalization
    return ZSCORE(smoothed_signal)