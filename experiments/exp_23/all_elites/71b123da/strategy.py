from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Overnight gap component (mean-reversion of gap)
    # Using log-gap to normalize pricing discrepancies across names
    gap = np.log(open_p / (close.shift(1) + 1e-6))
    
    # 2. Liquidity: Relative turnover rank to capture institutional flow
    # Using 20-day median to smooth liquidity signals before ranking
    rel_turnover = val.rolling(20).median()
    
    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    # Parkinson provides a better range-based dispersion measure than close-to-close std
    parkinson = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 4. Mechanism: Interaction of gap-reversion and relative turnover
    # Capturing alpha where overnight gaps are met with significant volume participation
    # Multiplicative interaction reduces overlap with simple price-momentum strategies
    interaction = (-gap) * RANK(rel_turnover)
    
    # 5. Volatility adjustment and normalization
    # Normalize by range volatility to ensure the signal doesn't blow up during spikes
    scaled_signal = interaction / (np.sqrt(vol_proxy) + 1e-6)
    
    # 6. Final cross-sectional rank for stable long-only book construction
    # Using RANK to ensure robust cross-sectional distribution and low turnover
    return RANK(scaled_signal)