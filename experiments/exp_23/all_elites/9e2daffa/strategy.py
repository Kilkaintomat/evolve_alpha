from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Institutional Conviction: VWAP divergence weighted by trading value
    # Divergence from VWAP captures micro-trend pressure
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility smoothed to reduce noise
    # 120-day smoothing window creates stability in the vol proxy
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 120)
    
    # 3. Residual Momentum: Idiosyncratic component via 60-day beta
    # Longer decay (120) reduces signal turnover compared to 60
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Regime Scaling: Damping by market volatility
    # Scaled by 1/(1+market_vol) to reduce signal intensity in high-risk regimes
    market_vol_regime = 1.0 / (1.0 + TS_STD(mkt, 20))

    # 5. Integrate microstructure, momentum, and regime awareness
    raw_signal = (momentum - vwap_divergence) * market_vol_regime
    
    # 6. Volatility adjustment: Normalize by volume-aware vol proxy
    final_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)