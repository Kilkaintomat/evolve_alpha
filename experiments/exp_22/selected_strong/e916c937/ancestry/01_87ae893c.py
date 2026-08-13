from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack data for cross-sectional processing; unstacking is necessary for cross-sectional rank operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    # Measures daily price range as an indicator of information-driven friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Term Structure: Ratio of short/long term vol
    # Measures regime-specific volatility to filter out momentum in high-volatility environments
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term_struct = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Residual Trend Component: Use EMA to capture persistent drift, neutral to market beta
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend_signal = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 4. Intraday Reversal: Captures overnight sentiment pressure
    # Exploits reversal of overnight gap relative to daily trend
    intraday_rev = RANK((o - c) / c.shift(1))

    # 5. Lottery-Effect Penalty: Relative range to volatility
    # Targets lottery-prone stocks by measuring spikes relative to local volatility regimes
    lottery_penalty = RANK(TS_MAX(ret, 20) / (TS_STD(ret, 60) + 1e-9))

    # 6. Amihud Liquidity-Divergence: Identifying price impact per unit volume
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_divergence = RANK(amihud - TS_MEAN(amihud, 60))

    # 7. Composite construction: combine signals with volatility scaling
    # Weights adjusted to integrate new intraday signals and volatility-normalized lottery penalties
    raw_signal = (0.4 * trend_signal + 0.2 * intraday_rev - 0.2 * cs_spread - 0.1 * amihud_divergence - 0.1 * lottery_penalty)
    scaled_signal = raw_signal * (1.0 / (vol_term_struct.pow(0.5) + 1e-9))

    # 8. Smoothing: Reduced EMA window to 20 to increase agility and responsiveness
    # This balances persistence with information retention and turnover costs
    return RANK(EMA(scaled_signal, 20))