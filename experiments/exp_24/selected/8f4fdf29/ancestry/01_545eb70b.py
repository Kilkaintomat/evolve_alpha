from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Amihud Liquidity Penalty: Rolling 252-day mean to capture structural liquidity
    amihud = (ret.abs() / (val + 1e-9)).rolling(252).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Relative Volume: Identify structural volume growth over 252 days
    vol_mean = v.rolling(252).mean() + 1e-9
    rel_vol = v / vol_mean

    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
    raw_signal = momentum * rel_vol * liquidity_weight

    # 5. Trend Consistency: Synchronized to 252 days to align with smoothing horizon
    trend_consistency = RSQUARE_T(c, 252).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 252-day EMA to maximize persistence and force autocorrelation > 0.9
    ema_smooth = EMA(signal_filtered, 252)
    
    # 7. Beta-neutralization: Isolate idiosyncratic alpha using long-term lookback
    # Long lookback window reduces noise susceptibility identified in historical lineage
    beta = REGBETA(ret, mkt, 252)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for orderly long-only book participation
    return RANK(residual_alpha)