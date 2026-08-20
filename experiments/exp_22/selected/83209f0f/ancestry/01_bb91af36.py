from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use a longer window EMA(20) to capture persistent friction rather than intraday noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Logarithmic regime dampener
    # Using log-ratio of Parkinson volatility to avoid aggressive scaling instability
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = np.log(1.0 + EMA(park, 20) / (EMA(park, 120) + 1e-9))

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day EMA for increased persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback for lottery-junk suppression
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnight component: Smoothed gap signal with 20-day EMA decay
    # Slower decay favors persistent overnight momentum rather than daily gaps
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Composite construction: Dampen with log-scaled term structure
    # Weights optimized for stability and long-term alpha persistence
    scale = 1.0 / (vol_term_struct + 1.0)
    raw_signal = (0.5 * trend_signal + 0.3 * gap_signal - 0.15 * cs_spread - 0.05 * lottery_penalty) * scale

    # 7. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)