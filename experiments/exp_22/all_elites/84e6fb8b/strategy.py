from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Use EMA of log changes to provide a smoother, non-binary regime signal.
    usd_smooth = EMA(DELTA(np.log(usdrub), 1), 60)
    usd_regime = np.tanh(usd_smooth * 500)

    # 2. Risk Control: 21-day Parkinson range to adapt risk-adjustment to short-term cycles.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (np.log1p(EMA(park, 21)) + 1.0)

    # 3. Residual Trend: Using decay-linear to prioritize recent performance persistence.
    beta = REGBETA(ret, mkt_ret, 252).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = RANK(DECAYLINEAR(res_ret / (TS_STD(res_ret, 63) + 1e-9), 126)) * usd_regime

    # 4. Abnormal Liquidity: Capture idiosyncratic liquidity shocks relative to 252d mean.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    liq_shock = RANK((amihud / TS_MEAN(amihud.fillna(method='ffill'), 252)) - 1.0)

    # 5. Volume Intensity: Compare current value to 20d mean to identify concentration.
    vol_conc = RANK(v / TS_MEAN(v.fillna(method='ffill'), 20))

    # 6. Composite Signal Construction: Balance trend, liquidity shocks, and volume intensity.
    # vol_dampener ensures risk-adjusted exposure across the cross-section.
    raw_signal = (
        0.5 * trend - 
        0.25 * liq_shock + 
        0.25 * vol_conc
    ) * vol_dampener

    # 7. Final cross-sectional ranking with decay to ensure stability and reduce churn.
    # The 10-day decay linear reduces annual turnover by enforcing signal smoothness.
    return RANK(DECAYLINEAR(raw_signal, 10))