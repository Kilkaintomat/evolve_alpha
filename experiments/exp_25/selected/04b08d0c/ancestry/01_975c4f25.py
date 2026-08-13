from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, CORR, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    cp = c.shift(1)
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Context variable provided in panel

    # 2. Microstructure features
    # Price-VWAP divergence captures mean-reversion pressure
    price_pressure = (c - vwap) / (c + 1e-9)
    # Overnight gap captures institutional information flow
    gap = np.log(o / (cp + 1e-9))
    # Abnormal volume detects transient liquidity shocks
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Macro-regime tilt
    # Use USDRUB trend to condition signal strength in different regimes
    macro_trend = DELTA(usdrub, 60)
    
    # 4. Additive fusion
    # Standardizes features independently to avoid multiplicative skew
    raw_alpha = ZSCORE(price_pressure) + ZSCORE(gap) + ZSCORE(abnormal_vol)

    # 5. Apply macro-regime conditioning and smooth
    # Multiplicative macro filter adjusts signal conviction; 90-bar decay improves responsiveness
    combined_alpha = raw_alpha * macro_trend
    smoothed_alpha = DECAYLINEAR(combined_alpha, 90)

    # Return cross-sectional rank for stable long-only book
    return RANK(smoothed_alpha)