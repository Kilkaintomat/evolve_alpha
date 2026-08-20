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

    # 1. Continuous Macro-Conditioning: Use tanh of 60d trend to smooth regime transitions.
    usd_trend = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Risk Control: Parkinson range volatility dampener, window 30d for faster responsiveness.
    # Dampens signal in high-volatility regimes to avoid noisy outliers.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 30)) + 1.0)

    # 3. Residual Trend: 126d decay-linear residual momentum.
    # Increased window to 126 to improve persistence and decrease turnover.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)

    # 4. Liquidity: Amihud liquidity shock to capture trading friction.
    # Using 126d TS_MEAN to improve stability of the liquidity baseline.
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 63) + 1e-9)

    # 5. Composite Construction: Blend trend and liquidity with regime tilt.
    raw_signal = (0.7 * trend * usd_regime - 0.3 * liq_shock) * vol_dampener

    # 6. Non-linear activation: Softened exponent 1.4 to amplify tails without excessive noise.
    # Using 20-bar DECAYLINEAR smoothing to reduce churn while keeping the signal responsive.
    final_signal = SIGNEDPOWER(DECAYLINEAR(raw_signal, 20), 1.4)

    return RANK(final_signal)