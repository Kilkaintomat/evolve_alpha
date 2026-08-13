from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure analysis
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Volatility-Adjusted Overnight Gap
    # Captured via Parkinson range to normalize by intraday realized volatility
    # Helps capture initial price discovery moves before active trading
    parkinson_vol = (np.log(high / (low + 1e-9) + 1e-9)**2) / (4 * np.log(2))
    vol_norm = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    gap = (open_p / close.shift(1)) - 1
    vol_adj_gap = gap / vol_norm

    # 2. Liquidity Shock Proxy
    # Using volume-to-average-volume ratio to identify regime-specific stress
    # High volume ratio relative to 60-bar mean often precedes reversal patterns
    avg_vol = TS_MEAN(volume, 60)
    v_ratio = volume / avg_vol.clip(lower=1e6)
    
    # 3. Microstructure Anomaly: Interaction of Gap and Liquidity
    # Combining volatility-adjusted overnight information with liquidity shocks
    # Expected reversal on high-volatility, liquidity-intensive gaps
    raw_signal = -1 * vol_adj_gap * v_ratio.pow(0.5)
    
    # 4. Final rank-based normalization
    # Ensures the factor is well-behaved for B2 projection without excessive autocorrelation
    # Removed DECAYLINEAR to improve immediate responsiveness to microstructure alpha
    return ZSCORE(RANK(raw_signal))