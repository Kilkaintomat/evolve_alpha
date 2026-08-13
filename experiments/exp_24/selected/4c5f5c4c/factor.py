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
    # Measures cost pressure; using 60-bar lookback for stability
    spread_proxy = (np.log(h / (l + 1e-9)))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 4. Amihud illiquidity interaction: penalize high cost-of-execution
    amihud = ret.abs() / (v + 1e-6)
    liquidity_penalty = 1.0 / (1.0 + amihud.rank(axis=1))

    # 5. Volatility-of-Volatility Dampener: Parkinson range stabilization
    # Prevents signal explosion during extreme market stress
    parkinson = np.log((h / (l + 1e-9)).clip(1, 10))**2
    vol_dampener = 1.0 / (1.0 + parkinson.rolling(60).std().clip(0, 2))

    # 6. Hybrid Signal: Combined momentum, gap, and liquidity quality
    raw_signal = (0.5 * momentum + 0.5 * overnight_gap) * liquidity_quality * liquidity_penalty * vol_dampener

    # 7. Smoothing: Increase EMA window to 252 to reduce turnover regularizer penalty
    # Aligns signal horizon with the fitness function's half-life
    ema_smooth = EMA(raw_signal, 252)
    
    # 8. Beta-neutralization: Isolate idiosyncratic alpha
    # A 126-day window provides a balanced regime-adaptation speed
    beta = REGBETA(ret, mkt, 126)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)