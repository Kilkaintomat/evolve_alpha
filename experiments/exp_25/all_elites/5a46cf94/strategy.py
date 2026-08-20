from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for cross-sectional operations
    close = panel['close'].unstack('secid')
    prev_close = panel['close'].unstack('secid').shift(1)
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Intraday pressure (divergence from VWAP)
    # Captures execution flow imbalances; normalized by price to scale across assets
    pressure = (close / vwap) - 1.0

    # 2. Overnight Drift: captures the gap between close and open
    # Distinct source of non-intraday alpha
    overnight = np.log(open_p / prev_close)

    # 3. Macro-Conditioning: continuous USDRUB sensitivity
    # Weight the pressure by the 60-day correlation to FX to isolate macro-driven regimes
    macro_weight = TS_CORR(ret, usdrub, 60)
    
    # Combine the signals
    # Macro-weighted pressure provides contextual alpha, while drift adds a orthogonal component
    raw_alpha = (pressure * macro_weight) + (0.5 * overnight)

    # 4. Smoothing: Apply 60-bar decay to reduce turnover
    # This balances responsiveness with the need for lower churn (autocorr improvement)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Final ranking for the long-only engine
    return RANK(smoothed_alpha)