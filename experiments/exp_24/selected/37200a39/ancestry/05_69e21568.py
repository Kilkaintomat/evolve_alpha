from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, ZSCORE, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    prev_c = c.shift(1)
    o = panel['open'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread (60-day) normalized by ZSCORE
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())
    
    # 2. Institutional Flow: Abnormal turnover captured via relative ratio
    abnormal_turnover = ZSCORE(turnover / (TS_MEAN(turnover, 20) + 1e-9))
    
    # 3. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=5).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
    
    # 4. Tail Risk/Falling Knife Penalty: Avoid stocks near their 252-day low
    rolling_max = TS_MAX(c, 252)
    dist_to_max = (c - rolling_max) / (rolling_max + 1e-9)
    momentum_filter = 1.0 + 0.5 * RANK(dist_to_max)
    
    # 5. Volatility-weighted Market Regime Filter
    # Use EMA cross but dampen with volatility regime
    mkt_vol = EMA(mkt_ret.abs(), 60)
    regime_score = (EMA(mkt_ret, 60) - EMA(mkt_ret, 252)) / (mkt_vol + 1e-9)
    regime_mask = np.tanh(3.0 * regime_score)
    
    # 6. Raw Alpha Construction
    raw_signal = (-0.3 * cs_spread - 0.3 * abnormal_turnover + 0.2 * RANK(trend_consistency)) * momentum_filter
    raw_signal = raw_signal * regime_mask
    
    # 7. Multi-horizon Signal Blending: Reduced decay windows to 60/120 to optimize turnover
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = 0.5 * sig_fast + 0.5 * sig_slow
    
    return RANK(smoothed_signal)