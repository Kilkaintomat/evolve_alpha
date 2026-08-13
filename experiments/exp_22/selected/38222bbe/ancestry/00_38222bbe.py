from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Using a 20-day EMA to capture persistent liquidity friction rather than intraday noise
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range for cleaning noisy intraday volatility data
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window for improved persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnight component: Smoothed gap signal with liquidity context
    # Extended EMA(20) to favor slower, more persistent momentum
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-Conditional Trigger: USDRUB trend dampener
    # Suppress signal activity when FX trends are extreme to improve regime robustness
    macro_damping = 1.0 / (1.0 + np.abs(SLOPE_T(usdrub, 20)))

    # 7. Composite construction: Term structure and macro dampening
    # Scaling by volatility and macro-condition creates a more robust rank order
    scale = 1.0 / (vol_term_struct + 1e-9)
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_damping

    # 8. Final ranking
    return RANK(raw_signal)