from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, LOG, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for vector operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Intraday pressure (Price vs VWAP)
    # Captures liquidity mean-reversion with a classic divergence sign
    pressure = -(c - vwap) / (c + 1e-9)
    
    # 2. Gap analysis: Capture non-trading hour momentum
    # Overnight gaps provide a distinct alpha source from intraday dynamics
    gap = LOG(o / prev_c.replace(0, np.nan))
    
    # 3. Liquidity: Smoothed Corwin-Schultz spread estimator
    # Applying a 5-day median filter to reduce noise inherent in daily range ratios
    ratio = (LOG(h / l))**2
    beta = ratio.rolling(2).max().rolling(5).median()
    gamma = (LOG(h.rolling(2).max() / l.rolling(2).min()))**2
    spread = (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma / (3 - 2 * np.sqrt(2)))
    
    # 4. Adaptive scaling to prevent spikes from dominating the ranking
    # Using rank-based normalization for robust distribution across the cross-section
    def robust_scale(s):
        return RANK(s)
    
    # 5. Signal Synthesis: Combine pressure, gap, and liquidity friction
    # Pressure and gaps are mean-reverting signals; spread captures friction
    raw_signal = ZSCORE(pressure) + ZSCORE(gap) + ZSCORE(robust_scale(spread))
    
    # 6. Temporal Smoothing: Reduced to 10 to increase signal responsiveness
    # Excessive smoothing was identified as a primary driver of high IC decay
    smoothed = EMA(raw_signal, span=10)
    
    # Final cross-sectional ranking for stable, robust portfolio construction
    return RANK(smoothed)