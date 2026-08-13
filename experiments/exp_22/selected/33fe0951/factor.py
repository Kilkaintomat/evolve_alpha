from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Stable beta estimation using 252-day window
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Amihud illiquidity to capture institutional order flow
    amihud = (res_ret.abs() / (val + 1e-6)).replace([np.inf, -np.inf], np.nan)
    liq_factor = RANK(EMA(amihud, 60))

    # 3. Microstructure indicator: VWAP vs Close price pressure
    # Captures intraday mean-reversion friction; normalized for cross-sectional comparison
    price_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 4. Continuous Macro Regime Filter (USDRUB)
    # Using tanh to smooth the transition between regimes compared to binary sign()
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = np.tanh(usd_delta * 10.0)

    # 5. Trend Component
    # 40-day EMA of residual returns for moderate persistence
    trend = RANK(EMA(res_ret, 40))

    # 6. Composite signal construction
    # Combining momentum, liquidity, and microstructure pressure adjusted by macro regime
    raw_alpha = usd_regime * (0.5 * trend - 0.3 * liq_factor + 0.2 * price_pressure)

    # 7. Final ranking with adaptive smoothing
    # Using 5-day DECAYLINEAR to improve responsiveness to recent alpha signals
    return RANK(DECAYLINEAR(raw_alpha, 5))