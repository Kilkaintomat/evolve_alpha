from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX, DECAYLINEAR, SIGNEDPOWER, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # Calculate beta-residual returns
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret

    # 1. Microstructure: Corwin-Schultz proxy
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 20))

    # 2. Dynamic Volatility Scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_term = EMA(park, 20) / (EMA(park, 120) + 1e-9)

    # 3. Dual-Horizon Momentum
    # Combining 60d short-term persistence with 180d long-term trend for robustness
    short_trend = RANK(EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))
    long_trend = RANK(EMA(res_ret, 180) / (TS_STD(res_ret, 180) + 1e-9))
    trend = 0.6 * short_trend + 0.4 * long_trend

    # 4. Amihud Liquidity-Divergence
    amihud = (res_ret.abs() / vol.replace(0, 1e-9))
    amihud_diverg = RANK(SIGNEDPOWER(amihud - TS_MEAN(amihud, 20), 0.5))

    # 5. Vol-of-Vol constraint replacing noisy regime filter
    # Captures instability in volatility to dampen signals during stress
    vol_of_vol = RANK(TS_STD(park, 20))

    # 6. Lottery-Effect Penalty
    lottery = RANK(TS_MAX(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9))

    # 7. Composite Signal
    raw_signal = (0.3 * trend - 0.15 * cs_spread - 0.15 * amihud_diverg - 0.2 * vol_of_vol - 0.2 * lottery)
    scaled_signal = raw_signal / (vol_term.pow(0.5) + 1e-9)

    # 8. Smoothing: Extended 32d decay to reduce annual turnover and improve signal recency consistency
    return RANK(DECAYLINEAR(scaled_signal, 32))