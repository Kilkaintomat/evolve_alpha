from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures mean reversion potential to institutional price
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Overnight Gap Alpha: Mean reversion on overnight gaps
    # Gap-filling mechanism adds non-momentum alpha
    gap = np.log(open_p / close.shift(1) + 1e-6)
    gap_signal = -np.sign(gap)
    
    # 3. Path-Quality: Parkinson range volatility (20-day) for risk-normalization
    # Reduced sensitivity to spikes by using a slightly smoothed Parkinson measure
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 4. Residual Momentum: Use a 252-bar decay window to reduce turnover
    # Replacing EMA with DECAYLINEAR increases rank persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 5. Macro-Regime Filter: Use 120-day FX volatility for regime stability
    # Longer window stabilizes signal strength scaling
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(120).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Composite signal: Combine momentum, mean-reversion, and gap-filling
    # Interaction of mechanisms reduces style crowding
    raw_signal = (momentum - 0.2 * vwap_divergence + 0.1 * gap_signal) * regime_adj
    
    # 7. Normalize by volatility proxy and apply liquidity filter
    # Normalizing by volatility forces the factor to favor lower-risk assets
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 8. Final cross-sectional normalization for stability
    return ZSCORE(scaled_signal * liq_filter)