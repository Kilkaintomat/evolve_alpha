from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Parkinson range volatility dampener to adjust for local risk regimes
    parkinson = ((np.log(high) - np.log(low))**2) / (4 * np.log(2))
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(20).mean())
    
    # Overnight gap with shorter decay window to capture immediate microstructure
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = RANK(gap) * (np.log(volume / (vol_mean + 1e-6) + 1))
    gap_signal = DECAYLINEAR(gap_conviction * vol_dampener, 120)
    
    # Volume-weighted price pressure to capture liquidity based mean reversion
    # Direct pressure captures microstructure friction
    pressure = RANK((close / (vwap + 1e-9) - 1.0) * vol_dampener)
    
    # Friction estimator using range volatility to highlight inefficient pricing
    ratio = (LOG(high / low))**2
    friction = RANK(ratio.rolling(20).mean())
    
    # Composite alpha generation with inverted sign to align with residual returns
    # Weighted components balance gap, mean reversion, and friction signals
    raw_signal = -1.0 * (0.5 * gap_signal + 0.3 * ZSCORE(pressure) + 0.2 * ZSCORE(friction))
    
    # Final cross-sectional ZSCORE to ensure stability for B2 projection
    return ZSCORE(raw_signal)