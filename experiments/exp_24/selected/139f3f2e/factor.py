from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures and ensure liquidity focus
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Overnight Gap: capture microstructure inefficiency
    overnight_gap = np.log(o / (c_prev + 1e-9))

    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy + Amihud
    # Extended interaction captures more persistent microstructure anomalies
    spread_proxy = (np.log(h / l + 1e-9))**2
    amihud = ret.abs() / (v + 1e-6)
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1) + ZSCORE(amihud))

    # 4. Relative Volume: Identify structural volume growth over recent 60-day window
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 5. Hybrid Signal: Combined momentum, gap, volume, and refined liquidity quality
    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * rel_vol * liquidity_quality

    # 6. Smoothing: Increase EMA window to 252 days to reduce turnover regularizer penalty
    # Matches the fitness function's 252-day half-life for recency weighting
    ema_smooth = EMA(raw_signal, 252)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha
    # Using a 126-day beta window for more stable regime adaptation
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ZSCORE to preserve information magnitude for long-only book
    return ZSCORE(residual_alpha)