from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, RANK, ZSCORE, TS_MEAN, RSQUARE_T, EMA, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for processing
    adj = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Idiosyncratic Momentum: Residual returns over 30 days
    # Beta estimated on 252 days for stability
    beta = REGBETA(ret, mkt, 252)
    resid_ret = ret - beta.shift(1) * mkt
    momentum = resid_ret.rolling(30).mean()
    
    # 2. Path Quality Component: Linear trend consistency
    # Penalizes noisy or non-trending momentum using 30-day R-squared
    trend_quality = RSQUARE_T(adj, 30)
    
    # 3. Macro-Liquidity Interaction
    # Abnormal volume normalized by 60-day history modulated by USDRUB trend
    vol_ma = v.rolling(60).mean()
    abnormal_vol = v / (vol_ma + 1e-9)
    macro_trend = TS_MEAN(DELTA(usdrub, 1), 20)
    
    # Combine: Momentum * Path Quality * (Abnormal Vol * macro regime)
    # This interaction filters for high-quality momentum during regime-relevant liquidity shocks
    raw_signal = momentum * trend_quality * (abnormal_vol * macro_trend)
    
    # 4. Smoothing: 60-day EMA to reduce churn and turnover costs
    # EMA is more stable than short-term DECAYLINEAR for high-turnover signals
    smoothed_signal = EMA(raw_signal, 60)
    
    # Return RANKed signal for cross-sectional robustness
    return RANK(smoothed_signal)