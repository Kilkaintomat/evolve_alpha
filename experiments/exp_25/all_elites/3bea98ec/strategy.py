from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, SIGNEDPOWER, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary raw price and flow data from the panel index
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure: Normalized Amihud Illiquidity proxy
    # Captured as price impact per ruble turnover to estimate microstructure friction
    illiquidity = np.abs(ret) / (val + 1e-6)
    
    # 2. Volatility Component: Parkinson range to penalize high-volatility names
    # Range based volatility is more stable than daily return std for microstructure
    parkinson_vol = np.log((h + 1e-9) / (l + 1e-9))**2
    vol_penalty = ZSCORE(TS_MEAN(parkinson_vol, 20))
    
    # 3. Flow Signal: Identify reversal-prone microstructure decay
    # Combining liquidity friction and volume-based momentum
    raw_signal = ZSCORE(ret) / (ZSCORE(TS_MEAN(illiquidity, 20)) + 1e-6)
    
    # 4. Integrate and penalize high volatility stocks
    # Subtract volatility penalty to keep long-only book in stable, lower-vol names
    composite = raw_signal - vol_penalty
    
    # 5. Smoothing and Consistency
    # Reduced window to 40 to allow for faster adaptation to regime shifts
    # DECAYLINEAR ensures recent data weights higher for better information horizon
    smoothed = DECAYLINEAR(composite, 40)
    
    # 6. Final cross-sectional normalization for ranking
    return ZSCORE(smoothed)