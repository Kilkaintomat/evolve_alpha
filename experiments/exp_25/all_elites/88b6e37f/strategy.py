from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for calculation
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Parkinson-style volatility proxy (H-L range), normalized by current price.
    # Captures microstructure dispersion more reliably than simple peak-recency.
    vol_range = (high - low) / (close + 1e-9)

    # 2. 60-day USDRUB trend as macro-regime filter.
    # Conditional logic: scale the volatility signal by the momentum of the FX rate to adapt to stress regimes.
    macro_trend = (usdrub - SHIFT(usdrub, 60)) / (SHIFT(usdrub, 60) + 1e-9)
    
    # 3. Composite logic: volatility-based microstructure signal modulated by macro-regime.
    # This forces the factor to bias towards higher/lower volatility based on macro environment.
    raw_signal = vol_range * (1.0 + macro_trend)

    # 4. DecayLinear smoothing: 60-bar window provides significant reduction in annual turnover.
    # This moves the rank autocorrelation closer to the desired 0.9 range, minimizing penalty.
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 5. Final RANK transformation: ensures cross-sectional stability across the 50-stock pool.
    # Returns the wide factor DataFrame as required by the mechanism harness.
    return RANK(smoothed)