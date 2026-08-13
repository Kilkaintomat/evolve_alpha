from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_STD, EMA, REGBETA, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Abnormal Volume: Volume divided by its 60-day SMA captures liquidity pressure.
    vol_sma = SMA_CN(v, 60, 1)
    abnormal_vol = v / (vol_sma + 1e-9)
    
    # 2. Momentum component: Trailing 60-day return to capture structural trends.
    # We use a longer window (60) to ensure persistence and reduce signal noise.
    mom = c / c.shift(60) - 1.0
    
    # 3. Combine microstructure (abnormal volume) and trend (momentum).
    # We subtract volume from momentum to account for liquidity-driven price friction.
    raw_signal = mom - abnormal_vol
    
    # 4. Volatility Scaling: Normalize intensity to handle different market volatility regimes.
    # This prevents high-vol stocks from dominating the ranking.
    vol_scale = TS_STD(ret, 21)
    scaled_signal = raw_signal / (vol_scale + 1e-9)
    
    # 5. Smoothing: Apply 60-day EMA to significantly reduce turnover.
    # This reduces trading costs and aligns with longer-term strategy persistence.
    smoothed_signal = EMA(scaled_signal, 60)
    
    # 6. Beta-Neutralization: Ensure the signal is pure alpha.
    # We use a 250-day rolling beta estimation.
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_signal - (beta.shift(1) * mkt)
    
    # The factor returns the residualized, smoothed, and scaled signal.
    return residual_alpha