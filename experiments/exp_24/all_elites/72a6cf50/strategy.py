from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')

    # 1. Momentum: 60-day trend capture
    momentum = (c / c.shift(60)) - 1.0

    # 2. Overnight Gap: Capture information diffusion (microstructure anomaly)
    overnight_gap = np.log(o / (c.shift(1) + 1e-9))

    # 3. Liquidity weighting: Static Amihud to penalize illiquid, high-impact names
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 4. Volatility-of-Volatility Dampener: Parkinson range-based stability filter
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    vol_dampener = 1.0 / (1.0 + np.exp(RANK(vol_of_vol) * 5.0 - 2.5))

    # 5. Volume Conviction: Relative volume
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 6. Hybrid Alpha construction: Combine momentum, gap, and microstructure factors
    raw_signal = (0.6 * momentum + 0.4 * overnight_gap) * rel_vol * liquidity_weight * vol_dampener

    # 7. Smoothing: Use 120-day DECAYLINEAR to enforce persistence and lower turnover
    smoothed_alpha = DECAYLINEAR(raw_signal, 120)
    
    # 8. Beta-neutralization: 252-day window for stable residual alpha
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional rank
    return RANK(residual_alpha)