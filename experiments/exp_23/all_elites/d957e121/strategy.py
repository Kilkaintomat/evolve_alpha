from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base inputs
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')  # Used for regime filtering

    # 1. Microstructure: VWAP-close divergence
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility scaled by median buffer
    # Median buffer prevents division by near-zero vol in calm regimes
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_median = parkinson.rolling(60).median() + 1e-4
    vol_proxy = DECAYLINEAR(parkinson / vol_median, 30) # Extended window for robustness
    
    # 3. Residual Momentum: Idiosyncratic return isolation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) # Extended window to reduce signal churn
    
    # 4. Integrate signals: Microstructure conditioned divergence
    raw_signal = momentum - vwap_divergence
    
    # 5. Regime-switching filter
    # Suppress signal when RUONIA (rate) volatility is high to improve consistency
    ruonia_vol = TS_STD(ruonia, 20)
    regime_mask = (ruonia_vol < ruonia_vol.rolling(252).median() * 2.0).astype(float)
    
    # 6. Normalize by volatility proxy and apply regime mask
    scaled_signal = (raw_signal / (np.sqrt(vol_proxy) + 1e-6)) * regime_mask
    
    # 7. Cross-sectional normalization for rank stability
    return ZSCORE(scaled_signal)