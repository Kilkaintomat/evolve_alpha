from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use faster EMA(10) to detect intraday friction shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Reduced windows (10, 30) to increase signal agility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 30) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 30-day window for faster response
    beta = REGBETA(ret, mkt_ret, 30).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 30) / (TS_STD(res_ret, 30) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback for stability
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnigh & Intraday micro-structure
    # Split capture of overnight gap and intraday reversal
    gap = (o / c_prev) - 1.0
    intraday = (o - c) / c_prev
    rel_vol = vol / TS_MEAN(vol, 30).replace(0, 1e-9)
    micro_signal = RANK(EMA(gap, 5) * rel_vol) + RANK(EMA(intraday, 5))

    # 6. Composite construction: Milder logarithmic dampener for high-vol regimes
    scale = 1.0 / (1.0 + np.log(1.0 + vol_term_struct))
    raw_signal = (0.35 * trend_signal + 0.3 * micro_signal - 0.2 * cs_spread - 0.15 * lottery_penalty) * scale

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)