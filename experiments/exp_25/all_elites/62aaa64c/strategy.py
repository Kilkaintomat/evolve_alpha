from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, ZSCORE, CORR, DECAYLINEAR, SHIFT, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core returns, volume, and price data for signal construction
    r = panel['ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = SHIFT(c, 1)
    
    # 1. Price-Volume divergence (60-day window for persistent trend)
    pv_div = CORR(r, v, 60)
    
    # 2. Overnight component (Gap) to capture microstructure microstructure effects
    gap = (o / pc) - 1.0
    
    # 3. Volatility normalization (shortened to 60 days to align with signal windows)
    vol_scale = TS_STD(r, 60)
    
    # 4. Composite signal combining flow divergence and overnight gap
    # Gaps are volatility-adjusted; combined signal is dampenend to ensure stability
    combined = pv_div + (gap / (vol_scale + 1e-9))
    
    # 5. Apply non-linear scaling to maintain cross-sectional dispersion
    # Dampens extreme outliers which often trigger high dispersion penalties
    scaled = SIGNEDPOWER(combined, 0.5)
    
    # 6. Faster smoothing (25-day) to reduce lag while keeping turnover manageable
    smoothed = DECAYLINEAR(scaled, 25)
    
    # 7. Final ranking
    return ZSCORE(smoothed)