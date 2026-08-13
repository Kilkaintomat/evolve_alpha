from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP divergence to isolate institutional flow
    # Abnormal volume helps filter noise; using log-ratio for better distribution properties
    abnormal_vol = vol / vol.rolling(60).mean()
    vwap_div = (close / (vwap + 1e-6) - 1.0) * abnormal_vol
    
    # 2. Path-Quality: Parkinson range log-squared range as a robust volatility proxy
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    
    # 3. Dynamic Volatility Regime Adjustment
    # Scaling momentum by vol change shocks prevents signal saturation in high-vol regimes
    vol_shock = parkinson.rolling(10).std()
    vol_proxy = EMA(parkinson, 60) + 0.5 * vol_shock
    
    # 4. Residual Momentum: Use 180-day decay for balance between signal speed and stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 5. Composite signal integration
    # Subtract vwap_div to exploit reversal-to-mean tendencies around VWAP
    raw_signal = momentum - 0.15 * vwap_div
    
    # 6. Normalize by vol_proxy to control for idiosyncratic risk and enhance cross-sectional rank stability
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Final cross-sectional normalization for a stable ranking
    return ZSCORE(scaled_signal)