from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and market data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day) to focus on idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    # Captures liquidity-driven inertia in individual stock price paths
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Path Quality: Volatility-normalized trend persistence (60-day window)
    # Z-scoring Parkinson ensures cross-sectional comparability
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (ZSCORE(parkinson) + 1.0 + 1e-9)

    # 4. Continuous Regime Filter: Signal strength instead of binary mask
    # Measures regime intensity to scale alpha rather than silencing it
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)

    # 5. Alpha Synthesis
    # Combine idiosyncratic persistence, lead-lag, and trend quality
    raw_signal = (0.4 * RANK(idiosyncratic_ret) + 
                  0.3 * RANK(lead_lag) + 
                  0.3 * RANK(trend_consistency))

    # 6. Long-lookback Smoothing (360/180) to enforce low signal turnover
    # Increased lookbacks to satisfy the < 10x turnover goal
    sig_core = DECAYLINEAR(raw_signal, 360)
    sig_trend = DECAYLINEAR(raw_signal, 180)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Multiply by regime strength for adaptive scaling
    final_signal = smoothed_signal * regime_strength

    return RANK(final_signal)