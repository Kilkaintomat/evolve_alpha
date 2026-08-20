from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, SHIFT, SIGNEDPOWER, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into cross-sectional format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')  # Macro regime proxy

    # 1. Microstructure pressure: Daily price deviation from VWAP
    # Provides a mean-reverting signal based on liquidity exhaustion
    pressure = (close / vwap) - 1.0

    # 2. Amihud liquidity proxy
    # Condition pressure on execution cost; high impact per unit turnover signifies information flow
    # Use 20-day mean of absolute return over turnover to smooth the liquidity indicator
    amihud = TS_MEAN(np.abs(ret) / (turnover + 1e-9), 20)
    conditioned_pressure = pressure / (amihud + 1e-9)

    # 3. Macro-conditioning with non-linear activation
    # SIGNEDPOWER(x, 0.5) dampens extreme macro moves, reducing sensitivity to noise
    macro_delta = usdrub - SHIFT(usdrub, 60)
    regime_filter = SIGNEDPOWER(macro_delta, 0.5)

    # 4. Composite signal combining microstructure and macro regime
    raw_signal = conditioned_pressure * regime_filter

    # 5. Persistent smoothing
    # Extended to 90 bars to improve signal decay horizon and reduce turnover costs
    smoothed_signal = DECAYLINEAR(raw_signal, 90)

    # 6. Final RANK for cross-sectional alpha
    # Standardizes the output to ensure market neutrality in the long-only book
    return RANK(smoothed_signal)