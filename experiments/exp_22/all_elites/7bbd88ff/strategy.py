from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime: Adaptive correlation between USDRUB and Brent
    # Captured via rolling correlation, serves as a dynamic regime filter
    macro_corr = CORR(usdrub.pct_change(), brent.pct_change(), 60)
    regime_tilt = np.tanh(macro_corr * 5.0)

    # 2. Adaptive Multi-scale Residual Trend: 30d beta estimation
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Blend 20d and 40d momentum for persistent trend capture
    trend_fast = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_slow = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    trend_signal = 0.2 * trend_fast + 0.8 * trend_slow

    # 3. Microstructure Gap Factor: Overnight vs Intraday performance
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = (overnight - intraday) / (TS_STD(ret, 60) + 1e-9)

    # 4. Liquidity: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Volatility Regime Scaling: Applied only to trend, not gap
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite signal: Trend is damped, Gap/Liq remain active
    # Multiplicative interaction via regime_tilt for macro-sensitivity
    raw_signal = (SIGNEDPOWER(trend_signal, 1.0) * regime_dampener * regime_tilt) + (0.5 * gap_anomaly) - (0.2 * liq_shock)

    # 7. Final rank with adjusted 24d DECAYLINEAR for improved turnover stability
    return RANK(DECAYLINEAR(raw_signal, 24))