from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime Factor: USDRUB trend to gate momentum
    # 126d window balances long-term regime persistence and local spikes
    usd_delta = (usdrub - usdrub.shift(126)) / (usdrub.shift(126) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Residual Trend: Beta-neutral momentum for idiosyncratic alpha
    # 63d window keeps the signal responsive while maintaining trend quality
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Measures cost of trading relative to volume, filtering for noise
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 4. Composite signal generation
    # Apply regime tilt to trend and dampen with liquidity shock
    # Nonlinear activation using SIGNEDPOWER to emphasize significant signal magnitude
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime - 0.5 * liq_shock, 1.2)

    # 5. Final smoothing to reduce turnover and enforce signal persistence
    # 20d EMA reduces high-frequency churn compared to 5d reversal
    return RANK(EMA(raw_signal, 20))