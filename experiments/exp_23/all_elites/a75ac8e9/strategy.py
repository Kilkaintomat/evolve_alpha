from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, DECAYLINEAR, RANK, TS_MAX, TS_MIN, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs for cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Structural Trend: Distance to 252-day high
    # Replaces residual momentum to capture longer-term regime persistence
    roll_max = TS_MAX(adj_c, 252)
    trend = adj_c / (roll_max + 1e-9) - 1.0

    # 2. Macro-Conditioning: USDRUB trend interaction
    # Condition signal weights by the recent macro regime (FX trend)
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    macro_weight = fx_trend.rolling(20).mean()

    # 3. Microstructure: Amihud Illiquidity Risk
    # Normalized cross-sectional measure to favor liquidity risk premiums
    amihud = abs(ret) / (value + 1e-6)
    liq_factor = RANK(amihud)

    # 4. Volatility Scaling: Parkinson range to capture volatility regime
    # Parkinson range provides a more robust estimate of true volatility than raw returns
    parkinson = (np.log(high / (low + 1e-9))**2)
    vol_damp = 1.0 / (DECAYLINEAR(parkinson, 60) + 1e-6)

    # 5. Combined Signal: Trend logic conditioned by macro and liquidity
    # Blends structural trend, liquidity-risk exposure, and macro-regime filtering
    raw_signal = (trend * macro_weight) * liq_factor * vol_damp

    # 6. Smoothing: Moderate decay window to balance persistence and recency
    final_signal = DECAYLINEAR(raw_signal, 45)

    # 7. Final cross-sectional ranking
    return RANK(final_signal)