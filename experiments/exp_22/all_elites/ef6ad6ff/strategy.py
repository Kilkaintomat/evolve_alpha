from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Regime: Relative USDRUB change, 60d window for faster tracking
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 15.0)

    # 2. Multi-scale Residual Trend: Faster beta-neutral momentum (20d/63d)
    # Use 20d beta to capture recent sensitivity shifts
    beta = REGBETA(ret, mkt_ret, 20).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = res_ret.rolling(15).mean() / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = res_ret.rolling(63).mean() / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.5 * trend_fast + 0.5 * trend_slow

    # 3. Gap Factor: Overnight normalized by Parkinson range instead of simple return std
    parkinson_vol = np.log(h / l.replace(0, 1e-9))**2 / (4.0 * np.log(2.0))
    gap = (o / c_prev - 1.0) / (np.sqrt(parkinson_vol.rolling(20).mean()) + 1e-9)

    # 4. Microstructure: Amihud liquidity shock
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 63)) / (TS_STD(amihud, 63) + 1e-9)

    # 5. Composite signal: Remove smoothing to preserve signal freshness
    raw_signal = SIGNEDPOWER(trend_signal * macro_regime + 0.4 * gap - 0.3 * liq_shock, 1.0)

    # 6. Final cross-sectional ranking
    return RANK(raw_signal)