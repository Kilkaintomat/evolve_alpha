from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, EMA, RSQUARE_T, REGBETA, ZSCORE, TS_STD, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack pricing and market data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Structural Beta-residual Alpha (252-day)
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Lead-lag: Cross-sectional correlation with lagged market return
    lead_lag = TS_CORR(ret, mkt_ret.shift(1), 60)

    # 3. Abnormal turnover component to capture liquidity shocks
    abnormal_turnover = ZSCORE(turnover / (TS_MEAN(turnover, 20) + 1e-9))

    # 4. Path Quality: Volatility-normalized trend persistence (60-day window)
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(60, min_periods=30).mean()
    trend_consistency = RSQUARE_T(c, 60) / (parkinson + 1e-9)

    # 5. Continuous Regime Filter: Tanh-scaling based on market trend momentum
    mkt_ema_f = EMA(mkt_ret, 60)
    mkt_ema_s = EMA(mkt_ret, 252)
    regime_score = (mkt_ema_f - mkt_ema_s) / (TS_STD(mkt_ret, 60) + 1e-9)
    regime_mask = np.tanh(3.0 * regime_score)  # Continuous weighting for exposure

    # 6. Alpha Synthesis
    # Combine idiosyncratic persistence, lead-lag, abnormal turnover, and trend quality
    raw_signal = (0.3 * RANK(idiosyncratic_ret) + 
                  0.3 * RANK(lead_lag) + 
                  0.2 * RANK(abnormal_turnover) +
                  0.2 * RANK(trend_consistency))

    # 7. Smoothing to enforce turnover targets (120/60 windows)
    # Reduced windows to improve signal capture responsiveness
    sig_core = DECAYLINEAR(raw_signal, 120)
    sig_trend = DECAYLINEAR(raw_signal, 60)
    smoothed_signal = 0.6 * sig_core + 0.4 * sig_trend
    
    # Apply continuous regime scaling
    final_signal = smoothed_signal * regime_mask

    return RANK(final_signal)