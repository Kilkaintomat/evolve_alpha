from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')
    
    # 1. Parkinson range volatility dampener (slower window to reduce noise)
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).mean())
    
    # 2. Overnight Gap with increased smoothing span to reduce turnover
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    # Use rank normalization for conviction to handle outliers
    gap_conviction = RANK(gap) * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = EMA(gap_conviction * vol_dampener, span=252)
    
    # 3. Intraday Price Pressure (Mean Reversion)
    # Normalise components before combination for distribution alignment
    pressure = RANK(((close / (vwap + 1e-9)) - 1.0) * vol_dampener)
    
    # 4. Microstructure friction estimator using adaptive rank-based scaling
    ratio = (LOG(high / low))**2
    spread = RANK(ratio.rolling(60).mean())
    
    # 5. Composite Alpha Generation with adaptive scaling
    # Use z-score on components to ensure unit variance and symmetry
    raw_signal = (0.4 * gap_signal) - (0.3 * ZSCORE(pressure)) + (0.3 * ZSCORE(spread))
    
    # Apply dividend interaction as a final scaling multiplier
    final_signal = raw_signal * (1.0 + 0.2 * RANK(div_yield))
    
    # Final cross-sectional ZSCORE to ensure stability for B2 projection
    return ZSCORE(final_signal)