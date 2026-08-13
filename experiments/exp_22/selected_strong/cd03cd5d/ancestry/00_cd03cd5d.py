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
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Scaling signal by regime volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Capture persistent drift via beta-neutral returns
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 5. Intraday Reversal: Exploiting the open-to-close price gap
    # Intraday returns capture distinct microstructure mean-reversion
    intraday_rev = RANK((o - c) / c.replace(0, 1e-9))

    # 6. Lottery-Effect Penalty: Capture sustained lottery-seeking regime
    lottery_penalty = RANK(TS_MAX(ret, 60))

    # 7. Composite construction: Rebalanced weights to increase microstructure alpha
    # Increased focus on microstructure (cs_spread + amihud) and added intraday reversal
    raw_signal = (0.3 * trend_signal - 0.25 * cs_spread - 0.3 * amihud_divergence + 0.2 * intraday_rev - 0.1 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced window to 15 to allow higher factor responsiveness
    # This balances turnover costs with short-term alpha capture
    return RANK(EMA(scaled_signal, 15))