from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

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
    # Using 10d EMA for better responsiveness than 20d
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Filter out momentum in high-volatility environments
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Use 40d EMA for more agility than 60d
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Hybrid Reversal: Combined intraday and overnight gap
    # Captured with 5d EMA to detect short-term mean reversion
    intraday_rev = (o - c) / c_prev.replace(0, 1e-9)
    overnight_gap = (o - c_prev) / c_prev.replace(0, 1e-9)
    rev_signal = RANK(EMA(intraday_rev + overnight_gap, 5))

    # 5. Lottery-Effect Penalty: Relative range to volatility
    # Targets lottery-prone stocks with more restrictive window
    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 40) + 1e-9))

    # 6. Amihud Liquidity-Divergence: Identifying price impact
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 40))

    # 7. Composite construction: combine signals with volatility scaling
    # Increased weights on reversal and trend signals
    raw_signal = (0.35 * trend_signal + 0.35 * rev_signal - 0.15 * cs_spread - 0.1 * amihud_divergence - 0.05 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: 10-bar DecayLinear to reduce turnover while maintaining recency
    return RANK(DECAYLINEAR(scaled_signal, 10))