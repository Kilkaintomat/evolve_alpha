from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for efficient cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)
    
    # 2. Path-Quality: Parkinson range volatility scaled by turnover, smoothed over 120 days
    parkinson = (np.log(np.maximum(high / (low + 1e-8), 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    
    # 3. Residual Momentum: Isolate idiosyncratic component with a 252-bar window to enforce persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 252)

    # 4. Macro-Regime Filter: Adjust for FX volatility to protect signal during macro shifts
    fx_vol = (usdrub / usdrub.shift(1) - 1.0).rolling(60).std()
    regime_adj = 1.0 / (fx_vol.rolling(60).median() + 1e-6)

    # 5. Integrate momentum and microstructure divergence
    raw_signal = (momentum - 0.2 * vwap_divergence) * regime_adj
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Tighter 20-bar Amihud liquidity threshold to focus on tradable assets
    amihud = abs(ret) / (val + 1e-6)
    liq_threshold = amihud.rolling(20).median()
    liq_filter = (amihud <= liq_threshold).astype(float)
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization for a stable ranking
    return ZSCORE(final_signal)