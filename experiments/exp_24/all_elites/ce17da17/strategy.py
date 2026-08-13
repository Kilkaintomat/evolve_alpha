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
    vol = panel['value'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day) focusing on idiosyncratic skill
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity metric to filter out microstructure noise
    amihud = (ret.abs() / (vol + 1e-9)).rolling(60).mean()
    
    # 3. Path Quality: Volatility-normalized trend persistence (60-day window)
    # Using a 60-day EMA of Parkinson volatility to stabilize the denominator
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    vol_stable = EMA(parkinson, 60)
    trend_consistency = RSQUARE_T(c, 60) / (ZSCORE(vol_stable) + 1.0 + 1e-9)

    # 4. Continuous Regime Filter: Signal strength scaling
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_strength = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)

    # 5. Alpha Synthesis: Combine idiosyncratic, consistency, and liquidity
    # Inverted Amihud acts as a cross-sectional filter for higher quality signals
    raw_signal = (0.4 * RANK(idiosyncratic_ret) + 
                  0.3 * RANK(trend_consistency) - 
                  0.3 * RANK(amihud))

    # 6. Long-lookback Smoothing (500/250) to enforce low signal turnover
    # Increased lookbacks to satisfy the < 10x turnover goal
    sig_core = DECAYLINEAR(raw_signal, 500)
    sig_trend = DECAYLINEAR(raw_signal, 250)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Multiply by regime strength for adaptive scaling
    final_signal = smoothed_signal * regime_strength

    return RANK(final_signal)