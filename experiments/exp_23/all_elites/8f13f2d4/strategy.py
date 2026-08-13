from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Improved VWAP divergence with institutional weighting
    vwap_div = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Residual Momentum with adaptive regime-switching
    # Use 252-day decay for persistence, scaled by inverse of 60-day return volatility
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    vol_regime = TS_STD(ret, 60) + 1e-6
    # Regime-switching coefficient dampens alpha in high-vol environments
    dynamic_coeff = 1.0 / (1.0 + vol_regime)
    momentum = DECAYLINEAR(resid_ret, 252) * dynamic_coeff

    # 3. Path-Quality: Parkinson range volatility scaled to filter noise
    park = (np.log(np.maximum(high / (low + 1e-6), 1.0001))**2)
    vol_proxy = DECAYLINEAR(park, 252)

    # 4. Integrate signals
    # Combine momentum and microstructure, normalized by volatility
    raw_signal = (momentum - 0.2 * vwap_div) / (np.sqrt(vol_proxy) + 1e-6)
    
    # 5. Apply non-linear squash (tanh) to maintain ranking information without hard truncation
    # This replaces rigid [-3, 3] clipping to preserve tail sensitivity
    squashed_signal = np.tanh(raw_signal)
    
    # 6. Final cross-sectional normalization
    return ZSCORE(squashed_signal)