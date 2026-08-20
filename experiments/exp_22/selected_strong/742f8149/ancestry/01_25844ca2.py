from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR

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
    # Captured with EMA(20) to smooth out high-frequency noise while retaining persistence
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure
    # Parkinson range ratio used to dampen signal during volatile regimes
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component
    # Beta-neutralized trend with 60-day window to capture persistent alpha
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Overnight component: Liquidity-weighted gap signal
    # Using 20-day EMA to reduce turnover while preserving overnight persistence
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20)) * RANK(vol / TS_MEAN(vol, 60).replace(0, 1e-9))

    # 5. Lottery Effect Penalty: 20-day lookback
    # Suppress lottery-junk stocks which typically underperform in long-only books
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 6. Composite construction
    # Combine signals and apply volatility-based dampening
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.1 * lottery_penalty) / (vol_term_struct + 1e-9)

    # 7. Final smoothing for turnover reduction
    # DECAYLINEAR(40) balances signal agility and turnover regularization
    return RANK(DECAYLINEAR(raw_signal, 40))