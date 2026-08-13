from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DECAYLINEAR, TS_MAX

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
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 5)) # Faster smoothing to capture intraday noise

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9))

    # 4. Overnight component: Sentiment divergence
    gap = (o / c.shift(1)) - 1.0
    rel_vol = vol / TS_MEAN(vol, 60)
    gap_signal = RANK(gap) * RANK(rel_vol)

    # 5. Lottery effect penalty: Avoid volatile junk by penalizing high recent max returns
    # This mitigates the poor tail-risk management reflected by the negative Martin ratio
    lottery_penalty = RANK(TS_MAX(ret, 5))

    # 6. Composite construction: combine signals with term-structure scaling
    # Include lottery penalty to filter out extreme volatile outliers
    raw_signal = (0.4 * trend_signal + 0.3 * gap_signal - 0.2 * cs_spread - 0.3 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Use DECAYLINEAR to improve responsiveness over static EMA
    # Reduces autocorrelation and improves information incorporation
    return RANK(DECAYLINEAR(raw_signal, 8))