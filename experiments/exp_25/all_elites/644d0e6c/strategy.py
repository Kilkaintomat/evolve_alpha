from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, RANK, ZSCORE, TS_ARGMAX, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # 1. Faster adaptive beta (60-bar) for improved idiosyncratic alpha isolation
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Robust trend persistence signal: days since last local high
    # This replaces the noisy VWAP pressure to capture trend persistence
    persistence = TS_ARGMAX(c, 20)
    
    # 3. Macro-context tilt: correlation with USDRUB to capture regime sensitivity
    # This adds diversification against standard style factors
    regime_tilt = TS_CORR(res_ret, fx, 60)
    
    # 4. Combine residual momentum with structural persistence and macro tilt
    # The multiplication interaction enforces that signals agree before exposure
    raw_signal = ZSCORE(res_ret.rolling(5).mean()) * ZSCORE(persistence) * ZSCORE(regime_tilt)
    
    # 5. Smoothing to reduce turnover and transaction costs
    # Increased window to 40-bars as per strategy_mutation/turnover_optimization insights
    smoothed_signal = EMA(raw_signal, 40)
    
    # Final cross-sectional ranking
    return RANK(smoothed_signal)