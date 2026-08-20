from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Macro-regime filter
    usd_delta = (usdrub / usdrub.shift(60) - 1.0)

    # Residual Trend (120d lookback)
    beta = REGBETA(ret, mkt_ret, 120).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = EMA(res_ret, 120)

    # Microstructure: VWAP pressure
    vwap_pressure = (c / vwap.replace(0, 1e-9)) - 1.0

    # Liquidity shock: Amihud-style divergence
    # Captures liquidity-driven alpha independent of momentum
    amihud = (ret.abs() / vol.replace(0, 1e-9))
    amihud_shock = amihud - TS_MEAN(amihud, 60)

    # Parkinson Volatility for risk-adjustment
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    park_vol = EMA(park, 120)

    # Non-linear composite signal using SIGNEDPOWER
    # Interaction of trend, macro, and microstructure shocks
    raw_signal = (SIGNEDPOWER(RANK(trend), 1.5) * 0.5 + 
                  RANK(usd_delta) * 0.25 - 
                  RANK(vwap_pressure) * 0.15 - 
                  SIGNEDPOWER(RANK(amihud_shock), 0.5) * 0.1)

    # Scale by Parkinson volatility to ensure regime-consistent sizing
    final_signal = raw_signal / (park_vol + 1e-9)

    # Smoothing to reduce turnover
    return RANK(DECAYLINEAR(final_signal, 40))