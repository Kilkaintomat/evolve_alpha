from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, SIGNEDPOWER, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid') # Using share-based turnover
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Residual Momentum: Use 60d decay-linear to capture idiosyncratic trends
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - (beta * mkt_ret)
    trend = DECAYLINEAR(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)

    # 2. Macro Tilt: USDRUB sensitivity
    # Captures regime-based performance shifts
    usd_regime = SIGN((usdrub / usdrub.shift(60)) - 1.0)
    macro_trend = trend * usd_regime

    # 3. Microstructure: Turnover divergence (Share-based)
    # Captures institutional volume pressure without price-volatility noise
    turnover_div = turnover - TS_MEAN(turnover, 60)

    # 4. Overnight Gap: Idiosyncratic sentiment impact
    gap = (o / c.shift(1)) - 1.0

    # 5. Composite signal construction
    # Using SIGNEDPOWER to sharpen tails and improve cross-sectional separation
    raw_signal = SIGNEDPOWER(0.4 * RANK(macro_trend) + 0.3 * RANK(gap) - 0.3 * RANK(turnover_div), 1.5)

    # 6. Final Ranking
    # Damped by EMA to stabilize the rank-series and reduce turnover costs
    return RANK(EMA(raw_signal, 5))