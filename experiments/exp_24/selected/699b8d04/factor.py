from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures and ensure liquidity focus
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Corwin-Schultz Spread Proxy: captures microstructure volatility (high/low ratio)
    # This provides a more robust liquidity measure than raw Amihud.
    spread_proxy = (np.log(h / l + 1e-9))**2
    liquidity_quality = 1.0 / (1.0 + spread_proxy.rolling(60).mean().rank(axis=1))

    # 3. Relative Volume: Identify structural volume growth over recent 60-day window
    vol_mean = v.rolling(60).mean() + 1e-9
    rel_vol = v / vol_mean

    # 4. Hybrid Signal: Momentum * Volume Conviction * Microstructure Liquidity Quality
    raw_signal = momentum * rel_vol * liquidity_quality

    # 5. Trend Consistency: Synchronized to 60 days to align with signal lookback
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 60-day EMA to maximize recent signal persistence while maintaining reactivity
    ema_smooth = EMA(signal_filtered, 60)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using 252-day beta window
    # Stable beta estimation avoids capturing excessive transient market noise.
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)