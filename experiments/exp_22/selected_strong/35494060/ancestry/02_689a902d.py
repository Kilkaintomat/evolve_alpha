from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, DECAYLINEAR, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # Using adj_close for returns and momentum to avoid corporate action noise
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Momentum: Use 252d decay to capture long-term residual trends
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Long-term trend provides a stable, low-turnover foundation
    trend = DECAYLINEAR(res_ret, 252)

    # 2. Microstructure: Parkinson Range for Volatility Suppression
    # Captured via log-squared high/low range to identify low-volatility anomalies
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_penalty = RANK(EMA(park, 60))

    # 3. Liquidity: Amihud-based friction proxy
    # Using share-based turnover to isolate friction from value-based volume
    amihud = (ret.abs() / turnover.replace(0, 1e-9))
    liq_factor = -1.0 * RANK(amihud)

    # 4. Smoothed Macro-Regime Filter
    # Replaced binary FX-flippers with a smooth EMA trend to reduce rank churn
    fx_trend = EMA(usdrub / usdrub.shift(60) - 1.0, 60)
    regime_mod = 1.0 + fx_trend

    # 5. Composite Construction: Combine momentum, volatility, and liquidity
    # Weights balanced to emphasize structural persistence over micro-anomalies
    raw_signal = (0.5 * RANK(trend) + 0.3 * liq_factor - 0.2 * vol_penalty) * regime_mod

    # 6. Rank-normalized output for cross-sectional stability
    return RANK(raw_signal)