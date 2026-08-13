from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Use tanh of 60d trend to smooth regime transitions (maintains regime sensitivity).
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Risk Control: Parkinson range volatility dampener, 30d for responsiveness.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)

    # 3. Residual Trend: 63d decay-linear residual momentum.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 63)

    # 4. Liquidity: Z-scored Amihud liquidity shock, 126d window to reduce noise and churn.
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite Construction: Blend trend and liquidity with regime tilt.
    raw_signal = (0.7 * trend * usd_regime - 0.3 * liq_shock) * vol_dampener

    # 6. Non-linear activation: Use SIGNEDPOWER 1.5 to reduce sensitivity to extreme tail noise,
    # and 40-bar smoothing to lower annual turnover cost (fitness improvement).
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 40), 1.5)

    return RANK(final_signal)