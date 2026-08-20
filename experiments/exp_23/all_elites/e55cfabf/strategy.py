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

    # 1. Microstructure: VWAP divergence weighted by value to isolate institutional conviction
    # Normalized by adding epsilon to avoid division by zero
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility
    # Increased smoothing to 125 bars to reduce high-frequency volatility noise
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 125)
    
    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    # Increased decay window to 125 bars to minimize churn and enhance persistence
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 125)

    # 4. Integrate microstructure and momentum with volume-weighted scaling
    # The factor prioritizes high-conviction, idiosyncratic price signals
    raw_signal = momentum - vwap_divergence
    
    # 5. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 6. Quality Filter: Amihud illiquidity (abs(ret)/value) to filter based on impact
    # Downweighting high-impact (illiquid) names to reduce execution slippage costs
    amihud = abs(ret) / (val + 1e-6)
    liq_filter = 1.0 - RANK(amihud)
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    # ZSCORE centers the signal cross-sectionally to allow for meaningful ranking
    return ZSCORE(final_signal)