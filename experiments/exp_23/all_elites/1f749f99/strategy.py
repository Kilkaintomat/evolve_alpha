from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = close.shift(1)
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence captures mean reversion potential
    vwap_divergence = (close / (vwap + 1e-6)) - 1.0
    
    # 2. Overnight Gap Alpha: Use binary sign to capture reversal, avoiding noise amplification
    gap = np.log(open_p / prev_close + 1e-6)
    gap_signal = -np.sign(gap)
    
    # 3. Path-Quality: Parkinson range volatility (20-day) for risk-normalization
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 20)
    
    # 4. Residual Momentum: Use DECAYLINEAR(120) instead of EMA for smoother signal persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 5. Macro-Regime Filter: Adjust signal strength using 60-day FX volatility for stability
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol + 1e-6)

    # 6. Composite signal: Combine momentum, gap reversal, and mean-reversion
    # Additive structure ensures stable rank behavior
    raw_signal = (momentum + 0.3 * gap_signal - 0.2 * vwap_divergence) * regime_adj
    
    # 7. Normalize by volatility proxy and apply liquidity filter
    # Scaling by vol_proxy promotes lower-risk assets
    scaled_signal = raw_signal / (vol_proxy + 1e-6)
    liq_filter = RANK(val)
    
    # 8. Final cross-sectional normalization for stable execution
    return ZSCORE(scaled_signal * liq_filter)