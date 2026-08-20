from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_MAX, TS_MIN, EMA, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking cross-sectional data efficiently
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure (institutional flow indication)
    vwap_pressure = (vwap - c) / (c + 1e-9)

    # 2. Short-term Reversal: 5-day return inverse
    # Captures mean reversion to dampen momentum-crowding
    rev_signal = -ret.rolling(5).sum()

    # 3. Structural Trend: Distance to 252-day high combined with 5-day min
    # Provides both trend-exhaustion and short-term range bound information
    dist_high = (c / TS_MAX(c, 252).replace(0.0, np.nan)) - 1.0
    dist_low = (c / TS_MIN(c, 5).replace(0.0, np.nan)) - 1.0
    trend_anchor = dist_high + 0.5 * dist_low

    # 4. Macro Tilt: USDRUB trend to signal regime-based risk
    macro_tilt = np.sign(SLOPE_T(usdrub, 20))

    # 5. Composite construction: Normalizing into cross-sectional Z-scores
    # Multiplicative interaction between microstructure pressure and macro regimes
    raw_signal = (ZSCORE(vwap_pressure) + ZSCORE(rev_signal) + ZSCORE(trend_anchor)) * macro_tilt

    # 6. Smoothing and final ranking
    # Increased decay window to 30 to stabilize turnover and improve RankIC robustness
    return RANK(DECAYLINEAR(raw_signal, 30))