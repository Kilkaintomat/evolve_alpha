from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Idiosyncratic component to decorrelate from momentum
    beta = REGBETA(ret, mkt_ret, 252)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Microstructure: Corwin-Schultz spread (60-day) for execution cost proxy
    # Clip prevents extreme values from skewing the ranking
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()
    
    # 3. Institutional Flow: Abnormal turnover to capture liquidity shocks
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)
    
    # 4. Mechanism expansion: Vol-of-Vol proxy to capture regime risk premium
    # Ratio of short-term to long-term volatility identifies changing market conditions
    vol_of_vol = TS_STD(ret, 20) / (TS_STD(ret, 252) + 1e-9)
    
    # 5. Path Quality: Volatility-normalized trend persistence
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = RSQUARE_T(c, 20) / (parkinson + 1e-9)
    
    # 6. Sharp Regime Filter: Tanh filter to sharpen reaction to market volatility
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(4.0 * (mkt_ema_fast - mkt_ema_slow))
    
    # 7. Raw Alpha Construction with dynamic component weighting
    # Components balanced by their relative stability
    raw_signal = (-0.25 * RANK(cs_spread) - 0.25 * RANK(abnormal_turnover) + 
                  0.2 * RANK(trend_consistency) + 0.15 * RANK(idiosyncratic_ret) - 0.15 * RANK(vol_of_vol))
    raw_signal = raw_signal * regime_mask
    
    # 8. Optimized Blending: Increased decay windows to 60/120 to reduce turnover/churn
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = 0.5 * sig_fast + 0.5 * sig_slow
    
    # Final return rank
    return RANK(smoothed_signal)