from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    daily_ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure: Parkinson range volatility ratio
    park = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 10) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Normalized by rolling volatility and decay-weighted performance
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Decay weighted performance adjustment for Martin ratio improvement
    trend_signal = RANK(EMA(res_ret, 40) / (TS_STD(res_ret, 40) + 1e-9)) * (1.0 + EMA(res_ret, 126))

    # 4. Lottery Effect Penalty: Increased weight to filter speculative bubbles
    lottery_penalty = RANK(TS_MAX(daily_ret, 5))

    # 5. Non-linear Volatility-Volume interaction to diversify style
    vol_vol_int = RANK(TS_STD(daily_ret, 20) * (vol / TS_MEAN(vol, 60)))

    # 6. Composite construction: combine signals with dynamic filtering
    # Increased lottery penalty weight (0.45) to reduce drawdown risk
    raw_signal = (0.3 * trend_signal + 0.2 * vol_vol_int - 0.2 * cs_spread - 0.45 * lottery_penalty) * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 7. Smoothing: Reduced EMA window to 5 to improve signal agility
    # This helps lower the autocorrelation and improves the RankIC t-stat
    return RANK(EMA(raw_signal, 5))