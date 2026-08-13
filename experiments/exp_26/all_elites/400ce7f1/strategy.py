from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, LOG, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap: captures institutional conviction behind gaps
    # Dividing by mean volume filters out low-conviction noise
    vol_mean = TS_MEAN(volume, 20)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    # Increased EMA span from 5 to 25 to reduce turnover and stabilize signal
    gap_signal = EMA(gap_conviction, 25) 
    
    # 2. Intraday Price Pressure: captures localized mean reversion relative to VWAP
    # Provides a microstructure-grounded counter-trend component
    price_pressure = (close / vwap) - 1.0
    
    # 3. Composite construction with rank-based normalization for robustness
    # Both signals are normalized to the [0,1] cross-sectional space before blending
    # SIGNEDPOWER prevents extreme price moves from skewing the final ranking
    raw_signal = SIGNEDPOWER(RANK(gap_signal), 0.5) - SIGNEDPOWER(RANK(price_pressure), 0.5)
    
    # 4. Final ZSCORE and ranking for cross-sectional stability
    # Ensures the factor remains neutral and comparable across different market regimes
    return ZSCORE(raw_signal)