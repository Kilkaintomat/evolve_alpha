from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure signal: price deviation from VWAP
    # Capturing temporary liquidity exhaustion and reversion
    pressure = (close / vwap) - 1.0
    
    # 2. Amihud illiquidity measure as a conditioning factor
    # Amihud = abs(return) / turnover; high values indicate low liquidity impact
    # Adding a small constant to prevent division by zero
    amihud = abs(ret) / (turnover + 1e-9)
    
    # 3. Liquidity-adjusted micro signal
    # We prefer signals that are high-pressure but have lower liquidity friction
    # This helps filter out noise-induced outliers in low-liquidity names
    raw_signal = pressure / (amihud + 1e-9)
    
    # 4. Persistence via DECAYLINEAR to improve Signal-to-Noise ratio
    # 40-bar window provides a balance between decay and turnover reduction
    smoothed_signal = DECAYLINEAR(raw_signal, 40)
    
    # 5. Final normalization to ensure robustness in the cross-section
    # Using ZSCORE for distribution stability followed by RANK to create the final factor
    return RANK(ZSCORE(smoothed_signal))