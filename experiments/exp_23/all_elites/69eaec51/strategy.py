from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: VWAP-close divergence
    # Measures liquidity pressure; relative distance from VWAP
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Vol-proxy: Parkinson range squared
    # Optimized window (60) to provide a stable dispersion proxy
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum: Idiosyncratic component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    
    # 4. Integrate signals: Apply stronger decay (90) to reduce turnover penalty
    # Combines micro-structure momentum with decay-weighted idiosyncratic returns
    momentum = DECAYLINEAR(resid_ret, 90)
    raw_signal = momentum - vwap_divergence
    
    # 5. Volatility-adjustment with robustness
    # Using square root of vol_proxy; epsilon increased for stability
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-4)
    
    # 6. Regime Filter: Macro-conditioned tilt
    # Dampen signal during high USDRUB volatility to improve Martin ratio
    usd_ret = (usdrub / usdrub.shift(1)) - 1.0
    usd_vol = EMA(np.abs(usd_ret), 60)
    regime_filter = 1.0 / (1.0 + usd_vol * 10.0)
    
    final_signal = scaled_signal * regime_filter
    
    # 7. Final cross-sectional output: Use RANK for robust ranking
    return RANK(final_signal)