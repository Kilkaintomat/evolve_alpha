from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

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
    # Increased window to 20 to improve stability and reduce noise sensitivity
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range for cleaning noisy intraday volatility data
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Beta-neutralized with 60-day window for persistence
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Lottery Effect Penalty: 20-day lookback for stability
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 5. Overnight component: Smoothed gap signal with liquidity context
    # Increased EMA to 20 to reduce sensitivity to single-day noise
    gap = (o / c.shift(1)) - 1.0
    gap_ema = EMA(gap, 20)
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap_ema) * RANK(rel_vol)

    # 6. Macro-Conditioned Tilt: USDRUB trend as a regime gate
    # Helps improve Martin recency by switching signal in adverse regimes
    macro_trend = (usdrub - usdrub.shift(60)) / usdrub.shift(60)
    macro_gate = np.sign(macro_trend)

    # 7. Composite construction: Milder logarithmic dampener for regime stability
    scale = 1.0 / (np.log1p(vol_term_struct) + 1e-9)
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * scale * macro_gate

    # 8. Final ranking: Rank the combined composite factor
    return RANK(raw_signal)