from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Use EMA to capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Overnight-Intraday Reversal component: exploit price pressure
    # New mechanism: (close - open) / open captures mean reversion of intraday moves
    intraday_rev = RANK((c - o) / o.replace(0, 1e-9))

    # 6. Lottery-Effect Penalty
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 7. Composite construction
    # Increased responsiveness by adding intraday reversal
    raw_signal = (0.4 * trend_signal - 0.2 * cs_spread - 0.2 * amihud_divergence - 0.1 * lottery_penalty - 0.1 * intraday_rev)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced window from 40 to 15 to lower autocorr and improve responsiveness
    return RANK(EMA(scaled_signal, 15))