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
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Shorter window (10) to catch faster liquidity shifts
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 10))

    # 2. Dynamic Volatility Term Structure
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 60) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 20))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Macro-Conditioning: USDRUB trend
    usd_trend = RANK((usdrub / usdrub.shift(20)) - 1.0)

    # 7. Lottery-Effect Penalty: Increased weight to filter high-vol junk
    lottery_penalty = RANK(TS_MAX(ret, 20))

    # 8. Composite construction
    raw_signal = (0.25 * trend_signal - 0.20 * cs_spread - 0.25 * amihud_divergence + 0.15 * intraday_rev - 0.10 * lottery_penalty + 0.1 * usd_trend)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 9. Final smoothing using DECAYLINEAR for recency bias
    # 5-day linear decay better prioritizes recent information flow
    return RANK(DECAYLINEAR(scaled_signal, 5))