from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, CORR, RSQUARE_T, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Volatility Normalization: Penalize high-volatility moves
    # This stabilizes the ranking by focusing on consistent, lower-dispersion alpha
    vol = TS_STD(ret, 60)
    norm_momentum = momentum / (vol + 1e-9)

    # 3. Lead-Lag Alpha: CORR(ret, mkt.shift(1), 60)
    # Captures delayed idiosyncratic sensitivity to recent market moves
    lead_lag = CORR(ret, mkt.shift(1), 60)

    # 4. Abnormal Volume: Intensity multiplier to filter conviction
    vol_mean = v.rolling(60).mean() + 1e-9
    abnormal_vol = (v / vol_mean).clip(0, 5)

    # 5. Non-linear combination: Momentum * Conviction * Lead-Lag
    raw_signal = norm_momentum * abnormal_vol * lead_lag

    # 6. Trend Consistency: Filter dampening signals in mean-reverting regimes
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 7. Hybrid Smoothing: EMA + DECAYLINEAR to enforce persistence and reduce churn
    # Windows aligned to capture medium-term alpha decay
    ema_smooth = EMA(signal_filtered, 60)
    smoothed_alpha = DECAYLINEAR(ema_smooth, 126)
    
    # 8. Beta-neutralization: Isolated idiosyncratic alpha
    # 250-bar window provides a stable basis for neutralization
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(residual_alpha)