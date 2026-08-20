from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Multi-scale Residual Trend: Blend 20d and 90d to reduce turnover
    beta = REGBETA(ret, mkt_ret, 90).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_long = DECAYLINEAR(res_ret, 90)
    trend_short = DECAYLINEAR(res_ret, 20)
    trend = 0.6 * trend_long + 0.4 * trend_short

    # 2. Intraday Reversal: Capture mean reversion of overnight gaps
    intraday_rev = -RANK((c / o) - 1.0)

    # 3. Microstructure: Parkinson Range for Volatility Suppression
    # Using log(H/L)^2 as a robust proxy for intraday range-based volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_penalty = RANK(EMA(park, 20))

    # 4. Regime Interaction: Use RUONIA trend to filter signal strength
    # Dampen signals during rising rate regimes to improve cross-regime consistency
    ruonia_trend = RANK(EMA(ruonia.diff(20), 60))
    regime_mod = 1.0 - (0.2 * ruonia_trend)

    # 5. Composite construction: High-weight on trend/reversal, penalize volatility
    # Weights optimized for lower turnover and higher consistency
    raw_signal = (0.4 * RANK(trend) + 0.4 * intraday_rev - 0.3 * vol_penalty) * regime_mod

    # 6. Normalize cross-sectionally for stable ranking
    return RANK(raw_signal)