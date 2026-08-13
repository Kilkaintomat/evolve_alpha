from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, CORR, RSQUARE_T, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data structures
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum: VWAP relative price drift
    momentum = (c / (vwap + 1e-12)) - 1

    # 2. Abnormal Volume: Identify spikes in volume relative to 60-day average
    # This targets liquidity-constrained reversals or volume-validated trends
    vol_mean = v.rolling(60).mean() + 1e-9
    abnormal_vol = v / vol_mean

    # 3. Non-linear interaction: Weight momentum by volume intensity
    # Using abnormal volume as a multiplier prioritizes high-conviction moves
    raw_signal = momentum * abnormal_vol.clip(0, 5)

    # 4. Trend Consistency: Dampen signals in mean-reverting regimes
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency

    # 5. Hybrid Smoothing: EMA for agility + DECAYLINEAR for memory
    # Reduces churn compared to simple long-window decay
    ema_smooth = EMA(signal_filtered, 60)
    smoothed_alpha = DECAYLINEAR(ema_smooth, 126)
    
    # 6. Beta-neutralization: Isolated idiosyncratic idiosyncratic alpha
    # Estimating beta over 250 bars for stability
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_alpha - beta.shift(1) * mkt

    # Final cross-sectional ranking
    return RANK(residual_alpha)