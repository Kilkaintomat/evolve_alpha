from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, SIGNEDPOWER, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro: Faster 60-day USDRUB regime tilt
    # Using shorter lookback to capture regime-switching momentum more dynamically
    usd_delta = (usdrub - usdrub.shift(60)) / (usdrub.shift(60) + 1e-9)
    macro_regime = np.tanh(usd_delta * 10.0)

    # 2. Residual Trend: Blend 15d and 63d momentum for multi-horizon capture
    beta = REGBETA(ret, mkt_ret, 63).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = EMA(res_ret, 15) / (TS_STD(res_ret, 15) + 1e-9)
    trend_slow = EMA(res_ret, 63) / (TS_STD(res_ret, 63) + 1e-9)
    trend_signal = 0.4 * trend_fast + 0.6 * trend_slow

    # 3. Gap Factor: Normalized overnight vs intraday performance (20d)
    gap = (o / c.shift(1) - 1.0) / (TS_STD(ret, 20) + 1e-9)

    # 4. Microstructure: Amihud liquidty shock (126d window)
    amihud = (ret.abs() / v).replace([np.inf, -np.inf], np.nan)
    liq_shock = (amihud - TS_MEAN(amihud, 126)) / (TS_STD(amihud, 126) + 1e-9)

    # 5. Composite signal: Linear weighting to preserve informative extremes
    # Removed SIGNEDPOWER to prevent suppression of high-alpha names
    raw_signal = (trend_signal * macro_regime + 0.3 * gap - 0.4 * liq_shock)

    # 6. Volatility-based scaling to dampen noise
    signal_vol = TS_STD(raw_signal, 20)
    final_signal = raw_signal / (signal_vol + 1e-9)

    # 7. Final cross-sectional ranking
    # Removed terminal smoothing EMA to reduce signal lag/autocorrelation
    return RANK(final_signal)