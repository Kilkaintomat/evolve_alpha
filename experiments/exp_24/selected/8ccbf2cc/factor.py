from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, REGBETA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures for cross-sectional processing
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: 60-day momentum to capture recent trends
    momentum = (c / c.shift(60)) - 1.0

    # 2. Liquidity Penalty: 60-day Amihud to capture current regime liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Volatility-of-Volatility Dampener: Parkinson range-based stability filter
    # Captures intraday volatility spikes that often precede trend exhaustion
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 4. Volume Conviction: Relative volume over 60 days
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 5. Hybrid Signal Assembly with non-linear dampening
    # Combining momentum, liquidity, and vol_of_vol to target high-conviction alpha
    raw_signal = momentum * rel_vol * liquidity_weight * vol_dampener

    # 6. Smoothing: 60-day DECAYLINEAR to improve persistence while lowering turnover
    # Reduces frequency of rank flipping compared to 252-day EMA
    smoothed_alpha = DECAYLINEAR(raw_signal, 60)
    
    # 7. Beta-neutralization: Idiosyncratic alpha relative to market
    beta = REGBETA(ret, mkt, 60)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional rank for long-only book participation
    return RANK(residual_alpha)