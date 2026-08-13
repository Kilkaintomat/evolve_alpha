from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data unstacking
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

    # 3. Amihud Illiquidity: capture cost-of-execution anomaly
    # Absolute daily return / volume identifies stocks where price is sensitive to trade size
    amihud = (ret.abs() / (v + 1e-9)).rolling(20).mean()
    
    # 4. Microstructure Liquidity Quality: Corwin-Schultz Spread Proxy
    spread_proxy = (np.log(h / l + 1e-9))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(20).mean().rank(axis=1))

    # 5. Hybrid Signal: combine alpha sources with liquidity constraints
    # Amihud factor acts as a denominator-like reduction for high-impact names
    raw_signal = (0.4 * momentum + 0.3 * overnight_gap) * liquidity_quality / (1.0 + RANK(amihud))

    # 6. Smoothing: Increase EMA window to 360 bars to dramatically reduce turnover regularizer penalty
    ema_smooth = EMA(raw_signal, 360)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using a 126-bar window to balance lag and stability
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(residual_alpha)