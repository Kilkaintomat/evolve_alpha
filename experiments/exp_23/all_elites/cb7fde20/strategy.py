from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data for alpha construction
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    s = panel['shares_outstanding'].unstack('secid') if 'shares_outstanding' in panel else 1e9
    fx = panel['usdrub'].unstack('secid') # FX as macro context
    
    # 1. Microstructure: Parkinson range (volatility) to capture intraday dispersion
    parkinson = (np.log(np.maximum(h / l, 1.0001))**2).rolling(20).mean()
    
    # 2. Liquidity & Momentum: Turnover-ratio adjusted returns
    turnover = v / s
    momentum = ret.rolling(20).mean()
    # Adjusting momentum by turnover penalizes low-liquidity spikes
    liquidity_adj_mom = momentum / (turnover.rolling(20).median() + 1e-9)
    
    # 3. Macro Regimes: Adapt signal strength to FX trend
    # TS_MEAN of FX changes identifies recent macro drift
    fx_trend = TS_MEAN(fx.diff(), 60)
    
    # 4. Hybridize and smooth: Combining signals to reduce reliance on one anomaly
    # Factor incorporates liquidity, volatility, and macro sensitivity
    base_signal = (liquidity_adj_mom / (parkinson + 1e-9)) * np.sign(fx_trend)
    
    # Smoothing: 60-bar DECAYLINEAR window reduces turnover and churn
    smoothed_signal = DECAYLINEAR(base_signal, 60)
    
    # Return Z-scored signal to enforce cross-sectional stability
    return ZSCORE(smoothed_signal)