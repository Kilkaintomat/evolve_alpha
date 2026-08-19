from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    # Using ret for momentum and vwap divergence for microstructure
    ret = panel['ret'].unstack('secid')
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Microstructure: VWAP divergence (Close/VWAP - 1)
    # Captures intraday buying/selling pressure exhaustion
    divergence = (close / vwap.replace(0, 1e-6)) - 1.0
    
    # Momentum: 60-bar lookback matches intraday liquidity decay profile
    momentum = ret.rolling(60).mean()
    
    # Additive ranking: Combine signals by rank to prevent magnitude-driven noise amplification
    # ZSCORE forces the distribution of the signal to be stable for long-only book construction
    signal = ZSCORE(RANK(divergence)) + ZSCORE(RANK(momentum))
    
    # DECAYLINEAR smoothing (90 bars) drastically reduces signal churn
    # This is necessary to minimize turnover regularizer penalty (the main fitness drag)
    factor = DECAYLINEAR(signal, 90)
    
    # Final cross-sectional normalization ensures ordinal ranking stability
    return ZSCORE(factor)