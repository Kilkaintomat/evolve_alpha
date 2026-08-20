from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Macro-conditioning: 20d trend of USDRUB as regime multiplier
    usd_delta = (usdrub / usdrub.shift(20)) - 1.0
    macro_regime = np.sign(usd_delta)

    # Multi-lookback momentum: 21d and 126d blend
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_fast = DECAYLINEAR(res_ret / (TS_STD(res_ret, 21) + 1e-9), 21)
    trend_slow = DECAYLINEAR(res_ret / (TS_STD(res_ret, 126) + 1e-9), 126)
    momentum = 0.4 * trend_fast + 0.6 * trend_slow

    # Microstructure: VWAP pressure
    vwap_pressure = c / vwap.replace(0, 1e-9) - 1.0

    # Overnight gap signal
    gap = (o / c.shift(1)) - 1.0

    # 252d Volatility dampener for long-term stability
    vol_dampener = 1.0 / (TS_STD(ret, 252) + 1e-9)

    # Composite signal: blending momentum, microstructure and gap
    raw_signal = (0.5 * momentum + 0.3 * vwap_pressure + 0.2 * gap) * macro_regime
    
    # Final signal construction: Ranking plus decay to reduce turnover
    return RANK(DECAYLINEAR(raw_signal * vol_dampener, 10))