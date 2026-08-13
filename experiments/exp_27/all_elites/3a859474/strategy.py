from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, TS_STD, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpacking necessary primitives
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure: Volume-conditioned return persistence
    # Capture liquidity-driven price discovery by checking if returns correlate with volume clusters
    flow = CORR(ret, vol, 20)
    
    # 2. Volatility-Exhaustion: Parkinson Volatility to measure range-based noise 
    # Parkinson range is less sensitive to overnight gap noise than close-close vol
    parkinson = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2))).rolling(20).mean().pow(0.5)
    vol_adj = 1.0 / (parkinson + 1e-6)
    
    # 3. Path Quality: Volatility-adjusted return trend
    # Penalize low-quality (high-vol, low-return) trends
    trend_strength = TS_MEAN(ret, 20) * vol_adj
    
    # 4. Ensemble Construction: Multiplicative alpha signal
    # Combine flow (persistence) with adaptive trend strength, gated by volatility
    raw_signal = RANK(flow) * RANK(trend_strength)
    
    # 5. Temporal Adaptive Scaling
    # Use DECAYLINEAR(20) to ensure responsiveness to current market microstructure
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # Final cross-sectional normalization
    # ZSCORE ensures stable input distribution for beta-neutral projection
    return ZSCORE(smoothed)