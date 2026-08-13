from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorization
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Macro-Regime Tilt: Capture FX sentiment influence on liquidity diffusion
    # Use the 20-day trend of USDRUB to conditionally flip or amplify the gap signal
    fx_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    fx_tilt = np.sign(fx_trend)

    # 2. Refined Gap and Intraday Pressure
    # Gap captures overnight news, Intraday captures liquidity-based mean reversion
    gap = (o / c_lag) - 1
    intraday = (c / (vwap + 1e-12)) - 1
    
    # 3. Abnormal Volume normalized by 60-day rolling ZSCORE to identify true intensity
    # Prevents arbitrary clipping by scaling based on current market distribution
    vol_ma = EMA(v, 60)
    abnormal_vol = ZSCORE(v / (vol_ma + 1e-12))

    # 4. Non-linear interaction between components using SIGNEDPOWER
    # Prevents outliers in pressure from hijacking the cross-section
    raw_alpha = (SIGNEDPOWER(gap * fx_tilt, 1.5) + SIGNEDPOWER(intraday, 1.5)) * abnormal_vol
    
    # 5. Smoothing signal: increased window to 60 to drastically reduce turnover tax
    # This enforces a longer information horizon, critical for surviving the 3bp fill fee
    smoothed = EMA(raw_alpha, 60)
    
    # 6. Final signal construction: Ranking ensures stability and cross-sectional neutrality
    # Adaptive penalty using TS_STD to dampen churn during high-volatility market regimes
    rank_signal = RANK(smoothed)
    z_signal = ZSCORE(smoothed)
    diff = (z_signal - SHIFT(z_signal, 1)).abs() / (TS_STD(z_signal, 20) + 1e-12)
    penalty = RANK(diff)
    
    # Return the penalized factor to prioritize stability without sacrificing directional edge
    return rank_signal - 0.3 * penalty