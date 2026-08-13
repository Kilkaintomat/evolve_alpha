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
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Path-Quality: Parkinson range volatility (20-day) for risk-normalization
    # Using a 20-day window captures recent volatility shifts quicker than 60-day
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 3. Residual Momentum: Use a 120-bar window to maintain persistence and slow turnover
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = EMA(resid_ret, 120)

    # 4. Macro-Regime Filter: Adjust signal strength using recent FX volatility
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(20).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 5. Composite signal: Combine momentum and mean-reversion
    # Use RANK(val) once as the sole liquidity constraint for the entire signal
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Normalize by volatility proxy and apply liquidity filter
    # Normalizing by vol_proxy forces the factor to favor lower-risk assets
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 7. Final cross-sectional normalization for stability
    return ZSCORE(scaled_signal * liq_filter)