from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Abnormal Turnover Component: Capture liquidity shocks
    # Ratio of daily volume to 20d median; identifies sudden liquidity bursts
    turnover_shock = tr / (tr.rolling(20).median() + 1e-9)

    # 3. Path Quality: Volatility-normalized trend persistence
    # Standardizing Parkinson volatility before trend calculation to remove cross-sectional noise
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (ZSCORE(parkinson) + 2.0)

    # 4. Continuous Regime Filter
    # Use market ZSCORE to weight factor intensity instead of binary mask
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_std = TS_STD(mkt_ret, 60) + 1e-9
    regime_weight = np.tanh(mkt_ema_f / mkt_std)

    # 5. Alpha Synthesis
    # Combine idiosyncratic persistence, turnover shocks, and trend quality
    # Using ZSCORE to bring components to a common scale before ranking
    raw_signal = (0.4 * ZSCORE(idiosyncratic_ret) + 
                  0.3 * ZSCORE(turnover_shock) + 
                  0.3 * ZSCORE(trend_consistency))

    # 6. Smoothing: Extended lookback windows to enforce low annual turnover
    # 500/250 windows aim to aggressively reduce churn toward the 10x target
    sig_core = DECAYLINEAR(raw_signal, 500)
    sig_trend = DECAYLINEAR(raw_signal, 250)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Filtered by continuous regime intensity
    final_signal = smoothed_signal * regime_weight

    return RANK(final_signal)