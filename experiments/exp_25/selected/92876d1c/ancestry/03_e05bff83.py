from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, DECAYLINEAR, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: VWAP pressure (close / vwap - 1.0)
    # Normalizing by turnover to penalize illiquid price noise
    vwap_pressure = ((c / (vwap + 1e-9)) - 1.0) / (turnover + 1e-9)

    # 2. Asset-specific macro-loading: Regress returns on USDRUB change
    # Captures individual stock sensitivity to currency regime shifts
    fx_diff = usdrub - SHIFT(usdrub, 1)
    fx_beta = REGBETA(ret, fx_diff, 60)

    # 3. Composite Signal formation
    # Combining microstructure signal with macro interaction
    # Using rank-based interaction to dampen outliers
    composite = RANK(vwap_pressure) * RANK(fx_beta)

    # 4. Smoothing: Higher window (90) to force lower turnover and persistence
    # DECAYLINEAR preserves trend history more effectively than EMA for long-term signals
    smoothed = DECAYLINEAR(composite, 90)

    # 5. Normalize for cross-section ranking stability
    return ZSCORE(smoothed)