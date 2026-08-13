from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure: Improved upper pressure with Parkinson Volatility normalization
    # Parkinson range uses high/low to capture intraday volatility robustly
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    upper_pressure = (h - np.maximum(o, c)) / vol_adj
    
    # 2. Beta Residualization: Ensure neutrality for B2 book
    # Use REGBETA to isolate idiosyncratic return components
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt
    
    # 3. Macro conditioning: USDRUB trend modulation
    # Aligning the factor with FX regimes (60-day trend)
    usdrub_trend = np.sign(usdrub - usdrub.shift(60))
    
    # 4. Signal construction: Pressure * Residual trend * Macro filter
    # Combining microstructure pressure with residual momentum and macro regime bias
    raw_signal = (upper_pressure + residual) * usdrub_trend
    
    # 5. Smoothing: Faster decay to capture short-lived microstructure alpha
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # Final cross-sectional ranking and ZSCORE
    return ZSCORE(RANK(smoothed))