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

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Use faster EMA(5) to capture intraday liquidity shifts better than EMA(10)
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Parkinson range as a cleaner intraday volatility measure
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component with Volatility-Adjusted Stability
    # Use residual returns normalized by a rolling regime-aware volatility measure
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Lottery Effect Penalty: Suppress high-volatility junk
    # Subtract rank of recent max daily return to avoid lottery stocks
    lottery_penalty = RANK(TS_MAX(ret, 5))

    # 5. Overnight component: Sentiment divergence with liquidity context
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60).replace(0, 1e-9)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 6. Composite construction: combine signals with term-structure scaling
    # Volatility term structure acts as a regime-filter for momentum
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Final ranking: use raw signal directly or lightly smoothed
    # Removed heavy EMA smoothing to increase responsiveness to regime shifts
    return RANK(raw_signal)