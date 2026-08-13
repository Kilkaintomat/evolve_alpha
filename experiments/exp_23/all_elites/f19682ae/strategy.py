from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA, TS_MEAN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Filter out beta impact to improve residual signal quality
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60)
    
    # 2. Adaptive Volatility Gate: Use cross-sectional rank of Parkinson range to normalize risk instead of static scaling
    parkinson = (np.log(np.maximum(high / (low + 1e-9), 1.0001))**2).rolling(20).mean()
    vol_gate = 1.0 - RANK(parkinson) # Normalize against universe-wide volatility
    
    # 3. Microstructure: Improve signal freshness with shorter EMA for spread and turnover
    spread_proxy = EMA(np.log(np.maximum(high / (low + 1e-9), 1.0001)), 5)
    abnormal_turnover = RANK(val / TS_MEAN(val, 60))
    
    # 4. Overnight Gap: Maintain but dampen with adaptive vol_gate to stabilize turnover
    overnight_ret = (open_p / (close.shift(1) + 1e-9)) - 1.0
    intraday_ret = (close / (open_p + 1e-9)) - 1.0
    gap_alpha = ZSCORE((overnight_ret - intraday_ret))
    
    # 5. Combined Signal: Balanced weighting to minimize style-max-corr
    raw_signal = (RANK(momentum) * 0.4) - (0.2 * RANK(spread_proxy)) + (0.2 * gap_alpha) + (0.2 * abnormal_turnover)
    
    # 6. Final Smoothing: 10-day EMA to reduce turnover costs while maintaining recency
    return RANK(EMA(raw_signal * vol_gate, 10))