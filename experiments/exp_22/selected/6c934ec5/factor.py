from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Shrinking window from 60 to 30 to improve signal decay horizon.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 20d Parkinson range for quicker regime-adaptive scaling
    # Shifting from 60d to 20d to reduce lag in volatility assessment.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 20) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk, replacing stagnant VWAP pressure.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Composite signal construction: blend momentum and liquidity-shock
    # Volatility-dampened trend combined with liquidity risk indicator.
    raw_signal = (0.7 * trend - 0.3 * amihud_shock) * vol_dampener

    # 5. Final Smoothing: 10-day DECAYLINEAR to balance turnover vs responsiveness
    # drastically reducing the 45d EMA load to fix high autocorrelation.
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    # 6. Final cross-sectional ranking
    return RANK(smoothed_signal)