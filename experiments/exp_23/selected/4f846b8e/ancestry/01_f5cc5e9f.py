from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Institutional pressure component
    price_imbalance = (close / (vwap + 1e-6) - 1.0) * RANK(val)
    
    # 2. Adaptive Parkinson range for dynamic volatility capture
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60) # Shortened window for better stress responsiveness
    
    # 3. Residual Momentum with 360-day decay
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 360)
    
    # 4. Market Lead-Lag Effect (new mechanism to lower style correlation)
    # Captures stock reaction to lagged market moves
    mkt_lag = mkt.shift(1)
    lead_lag = REGBETA(ret, mkt_lag, 20) 
    
    # 5. Amihud Shock: Microstructure liquidity friction
    amihud = (ret.abs() / (val + 1e-6))
    amihud_shock = amihud / amihud.rolling(60).mean()
    
    # 6. Combined signal with liquidity and lead-lag adjustments
    # Balancing momentum backbone with alpha-generating microstructure friction
    raw_signal = (momentum - 0.2 * price_imbalance) * (1.0 + 0.5 * lead_lag) / (amihud_shock + 0.5)
    
    # 7. Volatility normalization
    scaled_signal = raw_signal / (RANK(vol_proxy) + 0.1)
    
    # 8. Final cross-sectional normalization
    return ZSCORE(scaled_signal)