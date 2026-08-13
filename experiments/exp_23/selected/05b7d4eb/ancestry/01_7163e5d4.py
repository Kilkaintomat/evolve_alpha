from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: USDRUB 20-day trend captures FX sensitivity
    # This helps differentiate the signal from pure equity-momentum factors
    fx_trend = DELTA(usdrub, 20)
    
    # 2. Distance to rolling 252-day high (trend exhaustion proxy)
    roll_max = TS_MAX(high, 252)
    dist_to_high = (adj_c - roll_max) / (roll_max + 1e-9)

    # 3. Intraday gap reversal: captures overnight mean reversion
    gap_signal = -1.0 * ((open_p / close.shift(1)) - 1)

    # 4. Volatility damping via Parkinson range (10-day window for responsiveness)
    parkinson = (TS_MAX(high, 10) / (TS_MIN(low, 10) + 1e-9))
    vol_damp = 1.0 / (parkinson + 0.1)

    # 5. Amihud Liquidity Factor: target liquidity friction to avoid noise
    amihud = abs(ret) / (value + 1e-6)
    liq_factor = RANK(amihud)

    # 6. Combined Signal with macro-filter interaction
    # Non-linear interaction targets regime-specific momentum
    raw_signal = (dist_to_high + gap_signal) * vol_damp * liq_factor * RANK(fx_trend)

    # 7. Optimized smoothing: reduced to 15 to boost decay and responsiveness
    final_signal = DECAYLINEAR(raw_signal, 15)

    # 8. Final cross-sectional ranking
    return RANK(final_signal)