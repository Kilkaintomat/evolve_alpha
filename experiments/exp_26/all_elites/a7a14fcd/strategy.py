from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core primitives unstacked for daily cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Intraday vs Overnight decomposition
    # Captures microstructure sentiment shifts separate from daily momentum
    gap = np.log(open_p / close_prev)
    intraday = np.log(close / open_p)

    # 2. Flow trend conviction (60d correlation)
    # Tracks institutional persistence, mitigating noise-driven mean reversion
    conviction = TS_CORR(ret, vol, 60)

    # 3. Smooth Macro Regime Modulator
    # Tanh-based scaling allows smooth transition instead of binary gating
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_mod = 1.0 - np.tanh(RANK(fx_trend.abs()) * 2.0)

    # 4. Alpha Synthesis: Combining intraday/overnight signals with flow conviction
    # Using ZSCORE to normalize cross-sectionally before synthesis
    raw_alpha = (ZSCORE(conviction) - ZSCORE(intraday) - ZSCORE(gap)) * regime_mod

    # 5. Long-term smoothing for turnover control
    # 40-day EMA significantly reduces signal churn to meet turnover targets
    smoothed_alpha = EMA(raw_alpha, 40)

    # Final cross-sectional normalization ensures execution stability
    return RANK(smoothed_alpha)