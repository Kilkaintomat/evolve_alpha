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
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures mean reversion potential
    # Using a slightly larger divergence threshold to focus on institutional drifts
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility (60-day)
    # Switched to 60-day to provide a stable risk-normalization base
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 60)
    
    # 3. Residual Momentum: Use a 120-bar window with DECAYLINEAR to improve persistence
    # Using decaying weights reduces the impact of stale information while maintaining stability
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust signal strength using 60-day FX volatility
    # A 60-day window is less noisy than 20-day, leading to fewer abrupt state-sign changes
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Composite signal: Combine momentum and mean-reversion
    # Momentum is the primary driver; vwap_divergence acts as a mean-reversion control
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    # Scale by vol_proxy to favor lower-risk assets; RANK(val) ensures liquidity
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 7. Final cross-sectional normalization for stability in the ranking
    # ZSCORE forces the output into a distribution manageable by the long-only book
    return ZSCORE(scaled_signal * liq_filter)