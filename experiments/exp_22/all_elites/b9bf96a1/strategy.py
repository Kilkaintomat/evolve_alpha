from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Simple USD trend proxy, 126d window
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Adaptive Multi-scale Residual Trend: 30d beta window for consistency
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    # Blend momentum with higher weight on slow component (0.8) to capture persistent alpha
    trend_fast = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_slow = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    trend_signal = 0.2 * trend_fast + 0.8 * trend_slow

    # 3. Microstructure Gap Factor: Cross-sectionally normalized to stabilize influence
    overnight = (o / c_prev - 1.0)
    intraday = (c / o - 1.0)
    gap_anomaly = ZSCORE((overnight - intraday) / (TS_STD(ret, 60) + 1e-9))

    # 4. Liquidity: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Volatility Regime Scaling: Market vol dampener
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite signal: Trend, Gap, and Liquidity shock
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.5 * gap_anomaly - 0.2 * liq_shock, 1.0) * regime_dampener

    # 7. Final rank with increased 21d DECAYLINEAR smoothing to reduce turnover churn
    return RANK(DECAYLINEAR(raw_signal, 21))