from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)

    # 1. Microstructure: VWAP divergence weighted by turnover
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Overnight Gap: Capture information leakage from overnight trading
    gap = np.log(open_p / (prev_close + 1e-6))

    # 3. Path-Quality: Parkinson range volatility scaled by turnover
    # Increased smoothing to 120 to reduce sensitivity to regime shifts
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    
    # 4. Residual Momentum: Isolate idiosyncratic component
    # Increased decay to 180 to enforce persistence and lower turnover penalty
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 180)

    # 5. Integrate momentum, microstructure, and gap
    # Prioritize momentum and gap to satisfy turnover constraints
    raw_signal = momentum + (0.1 * gap) - (0.2 * vwap_divergence)
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Dynamic Amihud-based liquidity threshold
    # Median-based adaptive filter to focus on tradable assets
    amihud = abs(ret) / (val + 1e-6)
    liq_threshold = amihud.rolling(60).median()
    liq_filter = (amihud <= liq_threshold).astype(float)
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization
    return ZSCORE(final_signal)