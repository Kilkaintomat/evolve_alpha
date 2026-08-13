from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RSQUARE_T, CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction: unstacking to wide format for vectorized operations
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Decomposition of price action into overnight and intraday components
    # Capturing microstructure alpha by treating these as distinct signals
    gap = np.log(o / c_prev)
    intraday = np.log(c / o)

    # 2. Microstructure conviction: Rolling volume-return correlation (40-day)
    # Identifies flow persistence in microstructure-driven assets
    ret = c / c_prev - 1.0
    conviction = CORR(ret, v, 40)

    # 3. Path quality filter: RSQUARE_T captures trend strength (20-day)
    # Filters out noise-dominated periods that dilute IC
    path_quality = RSQUARE_T(c, 20)

    # 4. Volatility normalization: 40-day STD
    # Scales factors to comparable units for cross-sectional ranking
    vol_scaler = 1.0 / (TS_STD(ret, 40) + 1e-6)

    # 5. Composite Alpha Construction
    # Non-linear interaction between components, modulated by path quality
    # Higher volume-conviction and stronger trends amplify the alpha
    raw_alpha = (ZSCORE(gap) + ZSCORE(intraday)) * ZSCORE(conviction) * path_quality * vol_scaler

    # 6. Faster EMA smoothing (10-day) for responsiveness
    # Reduced window improves capture frequency at the cost of higher turnover
    smoothed_alpha = EMA(raw_alpha, 10)

    # 7. Final cross-sectional normalization for robust ranking
    return ZSCORE(smoothed_alpha)