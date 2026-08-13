from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MAX, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread (20-day) for friction
    hl_ratio = np.log(high / (low + 1e-9)) ** 2
    cs_spread = hl_ratio.rolling(20).mean()

    # 2. Volatilty-of-Volatility: Parkinson Range Volatility (20-day) used for tail-risk penalty
    parkinson = hl_ratio.rolling(20, min_periods=5).mean()
    vol_of_vol = TS_STD(parkinson, 20)

    # 3. Intraday Vol Dampener: Parkinson range normalized by 60-day average
    vol_dampener = parkinson / (parkinson.rolling(60).mean() + 1e-6)

    # 4. Liquidity Flow: Abnormal turnover
    abnormal_turnover = turnover / (turnover.rolling(20).mean() + 1e-9)

    # 5. Path Quality: Distance to 252-day high
    dist_high = (c / (TS_MAX(c, 252) + 1e-9)) - 1.0

    # 6. Market Regime: Smoother transition filter
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_filter = np.tanh(2 * (mkt_ema_fast - mkt_ema_slow))

    # 7. Alpha construction with explicit vol-of-vol tail penalty
    # Penalizing volatility-of-volatility helps stabilize drawdown management
    raw_signal = -0.3 * RANK(cs_spread) - 0.3 * RANK(abnormal_turnover) + 0.4 * dist_high - 0.2 * RANK(vol_of_vol)
    
    # Neutralize beta
    beta = REGBETA(raw_signal, mkt_ret, 40)
    alpha_signal = raw_signal - (beta.shift(1) * mkt_ret)
    
    # Apply regime and dampen noisy volatility regimes
    final_signal = (alpha_signal * regime_filter) / (vol_dampener + 0.5)

    # 8. Optimized Smoothing: Increased to 150 to reduce signal turnover/churn
    final_alpha = DECAYLINEAR(final_signal, 150)

    return RANK(final_alpha)