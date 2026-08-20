from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, DECAYLINEAR, REGBETA, RANK, TS_STD, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily calculations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: VWAP pressure (close / vwap - 1.0) 
    # Normalizing by turnover to penalize illiquid price noise and dampen outliers
    vwap_pressure = ((c / (vwap + 1e-9)) - 1.0) / (turnover + 1e-9)

    # 2. Asset-specific macro-loading: Regress returns on USDRUB change
    # Captures individual stock sensitivity to currency regime shifts
    fx_diff = usdrub - SHIFT(usdrub, 1)
    fx_beta = REGBETA(ret, fx_diff, 60)

    # 3. Macro-trend interaction: Slope of Brent to capture directional momentum bias
    # Allows the signal to flip based on commodity regime trends
    brent_slope = SLOPE_T(brent, 20)

    # 4. Composite Signal formation
    # Combine microstructure signal with macro interaction using additive rank logic
    # This mitigates outlier dominance compared to direct multiplication
    composite = RANK(vwap_pressure) + RANK(fx_beta) * np.sign(brent_slope)

    # 5. Smoothing: Increased window (120) to force lower turnover and maintain persistence
    # DECAYLINEAR preserves history more effectively for long-term signals
    smoothed = DECAYLINEAR(composite, 120)

    # 6. Normalize cross-sectionally to ensure robust ranking stability
    return ZSCORE(smoothed)