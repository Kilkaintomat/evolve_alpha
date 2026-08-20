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
    value = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud liquidity ratio (proxy for microstructure friction)
    amihud = (ret.abs() / (value + 1e-9)).rolling(60).mean()

    # 3. Path Quality: Volatility-normalized trend persistence (60-day window)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 4. Continuous Regime Scaling (sigmoid vs binary for coverage)
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_trigger = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(10.0 * regime_trigger)

    # 5. Alpha Synthesis
    # Combine idiosyncratic persistence, liquidity friction (Amihud), and trend quality
    raw_signal = (0.3 * RANK(idiosyncratic_ret) - 
                  0.3 * RANK(amihud) + 
                  0.4 * RANK(trend_consistency))

    # 6. Long-lookback Smoothing (400/200) to enforce low signal turnover
    # Increased lookbacks significantly to satisfy the < 10x turnover goal
    sig_core = DECAYLINEAR(raw_signal, 400)
    sig_trend = DECAYLINEAR(raw_signal, 200)
    smoothed_signal = 0.5 * sig_core + 0.5 * sig_trend
    
    # Apply continuous regime mask
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)