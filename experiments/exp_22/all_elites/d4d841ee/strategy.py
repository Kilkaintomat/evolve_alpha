from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    shifted_c = c.shift(1)
    fx = panel['usdrub'].unstack('secid')

    # 1. Multi-scale trend: use 20-day and 60-day momentum to improve signal duration
    mom_short = (c / c.shift(20)) - 1.0
    mom_long = (c / c.shift(60)) - 1.0
    trend = (0.6 * mom_short + 0.4 * mom_long)

    # 2. Overnight Gap: capture structural open-to-close inefficiency
    gap = (o / shifted_c) - 1.0

    # 3. Macro-tilt: calculate 20-day trend of USDRUB to condition equity sensitivity
    # This helps in filtering the signal during regime transitions
    fx_trend = (fx / fx.shift(20)) - 1.0
    macro_weight = np.sign(fx_trend)

    # 4. Assemble raw signal with macro weighting
    # Combine trend and gap, then modulate by macro trend
    raw_signal = (RANK(trend) + RANK(gap)) * macro_weight

    # 5. Smoothing: EMA(20) to manage turnover and improve persistence
    # EMA window chosen to balance signal responsiveness with turnover reduction
    smoothed_signal = EMA(raw_signal, 20)

    # 6. Apply ZSCORE for cross-sectional stability
    # Necessary for robust ranking across the liquid universe
    return ZSCORE(smoothed_signal)