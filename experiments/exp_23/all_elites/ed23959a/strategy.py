from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread estimator (simplified)
    # Captures liquidity friction from the High/Low range relative to prior bars
    high_low_ratio = np.log(high / low)**2
    spread_proxy = EMA(high_low_ratio, 20)
    
    # 2. Volatility normalization: EMA-smoothed Parkinson proxy
    # Using EMA(120) for denominator stability across regimes
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_norm = EMA(parkinson, 120)
    
    # 3. Residual Momentum: Idiosyncratic trend component
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    # 120-day smoothing for persistence, addressing high turnover
    momentum = EMA(resid_ret, 120)
    
    # 4. Volume-weighted alpha flow
    # Normalize volume to identify abnormal liquidity interest
    avg_vol = EMA(volume, 60)
    rel_vol = volume / (avg_vol + 1e-6)
    
    # 5. Composite Alpha Construction
    # Combine momentum and spread frictions, dampened by vol_norm
    # Spread proxy is used as a negative signal (high cost = lower performance)
    raw_signal = (momentum * rel_vol) - (spread_proxy)
    
    # 6. Normalize by smoothed volatility to dampen signal noise
    scaled_signal = raw_signal / (np.sqrt(vol_norm) + 1e-6)
    
    # 7. Final cross-sectional normalization
    return ZSCORE(scaled_signal)