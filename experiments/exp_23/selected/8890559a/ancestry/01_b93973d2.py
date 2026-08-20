from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_MEAN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; focus on price, volume, and volatility
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Macro-Micro Momentum: Capture trend using multi-scale decay-linear windows
    # Combining 20-day (tactical) and 60-day (structural) momentum to span information horizons
    fast_momentum = DECAYLINEAR(c - c.shift(20), 20)
    slow_momentum = DECAYLINEAR(c - c.shift(60), 60)
    raw_signal = (fast_momentum + slow_momentum) / 2.0
    
    # 2. Risk-adjustment: Use Parkinson range volatility (log(H/L)^2) to filter signals
    # Robustness against high-volatility spikes which often cause poor tail-performance
    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    vol_adj_signal = raw_signal / (parkinson + 1e-6)
    
    # 3. Volume-flow interaction: Normalize signal by relative volume to weigh convictions
    # Identifying abnormal volume helps filter out noise-driven price moves
    avg_vol = TS_MEAN(v, 20)
    rel_vol = v / (avg_vol + 1e-6)
    signal_with_flow = vol_adj_signal * rel_vol
    
    # 4. Beta-neutralization: Use 252-day window for stable residual alpha extraction
    # 252-day window prevents overfitting to transient market beta flips
    beta = REGBETA(signal_with_flow, mkt, 252)
    resid_signal = signal_with_flow - (beta.shift(1) * mkt)
    
    # 5. Final RANKing for consistent cross-sectional tail behavior
    # RANK ensures we are neutral to absolute signal magnitudes, focusing on relative performance
    return RANK(resid_signal)