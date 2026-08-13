from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Beta-neutral residual return with stable 252d estimation
    # Using longer window to avoid churn in beta estimates
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Amihud Illiquidity filter to isolate institutional flow
    # Captures price impact per unit of ruble turnover
    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    liq_factor = RANK(EMA(amihud, 60))

    # 3. Macro Regime Filter (USDRUB)
    # Adjusts signal intensity based on currency trend regime
    usd_trend = np.sign(TS_MEAN(DELTA(np.log(usdrub), 1), 60))

    # 4. Trend Component (Momentum)
    # 40-day EWMA of residual returns for moderate persistence
    trend = RANK(EMA(res_ret, 40))

    # 5. Composite signal construction
    # Fusing momentum with illiquidity to capture institutional accumulation
    # Scaling by USD trend to dampen regime-inconsistent signals
    raw_alpha = usd_trend * (0.7 * trend - 0.3 * liq_factor)

    # Final ranking
    # Using EMA smoothing to reduce signal churn while maintaining T+1 responsiveness
    return RANK(EMA(raw_alpha, 12))