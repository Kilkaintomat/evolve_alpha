from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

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

    # 3. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    spread_proxy = (np.log(h / l + 1e-9))**2
    # Using rolling mean to rank liquidity relative to the universe
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 4. Relative Volume: Identify structural volume growth over recent 60-day window
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 5. Hybrid Signal: Combined momentum, gap, volume, and liquidity quality
    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * rel_vol * liquidity_quality

    # 6. Smoothing: Increase EMA window to 180 to reduce turnover regularizer penalty
    ema_smooth = EMA(raw_signal, 180)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 60-day window 
    # A faster window allows for better adaptation to regime shifts
    beta = REGBETA(ret, mkt, 60)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)