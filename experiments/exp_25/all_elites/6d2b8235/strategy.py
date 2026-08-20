from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    prev_c = SHIFT(c, 1)

    # 1. Microstructure pressure: (Close - VWAP) / Close
    # Captured as a proxy for liquidity imbalances; 1e-9 added to prevent division by zero
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Macro-loading: Regress returns on USDRUB change
    # Captures individual stock sensitivity to currency shocks (exogenous context)
    fx_diff = usdrub - SHIFT(usdrub, 1)
    fx_beta = REGBETA(ret, fx_diff, 60)

    # 3. Combine microstructure signal with macro beta
    # This forces the factor to weight microstructure-driven anomalies by FX regime strength
    combined = pressure * fx_beta

    # 4. Smooth using DECAYLINEAR(45) to reduce noise and improve persistence
    # The window of 45 aligns with the observed ic_decay_horizon of 40-50 bars
    smoothed = DECAYLINEAR(combined, 45)

    # 5. Return the final cross-sectional rank
    # RANK ensures we focus on relative performance and avoids outlier sensitivity
    return RANK(smoothed)