from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    o = panel['open'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Normalized Corwin-Schultz spread
    hl_ratio = np.log((high / (low + 1e-9)).clip(1, 10)) ** 2
    cs_spread = ZSCORE(hl_ratio.rolling(60).mean())
    
    # 2. Institutional Flow: Normalized abnormal turnover
    abnormal_turnover = ZSCORE(turnover / (TS_MEAN(turnover, 20) + 1e-9))
    
    # 3. Path Quality: Trend consistency adjusted by Parkinson volatility
    parkinson = (np.log((high / (low + 1e-9)).clip(1, 10))**2).rolling(50, min_periods=20).mean()
    trend_consistency = ZSCORE(RSQUARE_T(c, 20) / (parkinson + 1e-9))
    
    # 4. Mechanism Expansion: Volatility-of-Volatility proxy
    vol_skew = ZSCORE(TS_STD(ret, 20) / (TS_STD(ret, 252) + 1e-9))
    
    # 5. Overnight Alpha: Gap normalized
    gap = ZSCORE(np.log(o / (c.shift(1) + 1e-9)))
    
    # 6. Regime Filter: Softened transition
    mkt_ema_fast = EMA(mkt_ret, 60)
    mkt_ema_slow = EMA(mkt_ret, 252)
    regime_mask = np.tanh(4.5 * (mkt_ema_fast - mkt_ema_slow))
    
    # 7. Raw Alpha Construction
    raw_signal = (-0.25 * cs_spread - 0.25 * abnormal_turnover + 
                  0.2 * trend_consistency + 0.15 * vol_skew + 0.15 * gap)
    raw_signal = raw_signal * regime_mask
    
    # 8. Optimized Blending: Extended horizons to lower turnover
    sig_fast = DECAYLINEAR(raw_signal, 60)
    sig_slow = DECAYLINEAR(raw_signal, 120)
    smoothed_signal = 0.5 * sig_fast + 0.5 * sig_slow
    
    return RANK(smoothed_signal)