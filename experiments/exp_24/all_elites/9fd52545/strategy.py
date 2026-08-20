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

    # 2. Amihud Liquidity Penalty: Normalize momentum by dollar volume volatility
    # This penalizes signals in illiquid stocks where momentum is likely noise
    amihud = (ret.abs() / (val + 1e-9)).rolling(60).mean()
    liquidity_weight = 1.0 / (1.0 + amihud.rank(axis=1))

    # 3. Abnormal Volume: Identify spikes in volume
    vol_mean = v.rolling(60).mean() + 1e-9
    abnormal_vol = (v / vol_mean).clip(0, 3)

    # 4. Hybrid Signal: Momentum * Volume Conviction * Liquidity Quality
    raw_signal = momentum * abnormal_vol * liquidity_weight

    # 5. Trend Consistency: Dampen signals in mean-reverting regimes
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 6. Smoothing: 90-day EMA to improve persistence and reduce churn
    ema_smooth = EMA(signal_filtered, 90)
    
    # 7. Beta-neutralization: Isolated idiosyncratic alpha
    # Using a 120-day window for regime-adaptive beta calculation
    beta = REGBETA(ret, mkt, 120)
    residual_alpha = ema_smooth - beta.shift(1) * mkt

    # Final cross-sectional ranking for long-only book participation
    return RANK(residual_alpha)