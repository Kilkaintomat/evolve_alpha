from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to create the cross-sectional view
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime Indicator: Relative USDRUB change, 126d window provides persistence
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Residual Trend: Use 30d beta for adaptation; blend 20d/40d with slow tilt
    # The 0.2/0.8 weighting favors persistent 40-day trends to stabilize output
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 20) / (TS_STD(res_ret, 20) + 1e-9)
    trend_slow = EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)
    trend_signal = 0.2 * trend_fast + 0.8 * trend_slow

    # 3. Microstructure Gap Factor: Overnight vs Intraday performance
    # ZSCORE normalization makes the gap signal cross-sectionally stable
    overnight = (o / c_prev) - 1.0
    intraday = (c / o) - 1.0
    gap_anomaly = ZSCORE((overnight - intraday) / (TS_STD(ret, 60) + 1e-9))

    # 4. Liquidity: Amihud illiquidity shock component
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = ZSCORE((amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9))

    # 5. Volatility Regime Scaling: Dampen ONLY the trend component during high volatility
    # This keeps mean-reversion (gap) active during market stress
    mkt_vol = TS_STD(mkt_ret, 20)
    regime_dampener = 1.0 / (1.0 + mkt_vol / TS_MEAN(mkt_vol, 252))

    # 6. Composite calculation: Combine components with specific structural dampening
    raw_signal = (trend_signal * macro_regime * regime_dampener) + (0.5 * gap_anomaly) - (0.2 * liq_shock)

    # 7. Final rank with increased 20d DECAYLINEAR smoothing to optimize turnover
    # Increased window from 12 to 20 to lower turnover regularizer impact
    return RANK(DECAYLINEAR(raw_signal, 20))