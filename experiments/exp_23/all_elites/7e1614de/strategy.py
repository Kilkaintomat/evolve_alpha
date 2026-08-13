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
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP divergence weighted by turnover to isolate institutional conviction
    vwap_divergence = ((close / (vwap + 1e-6)) - 1.0) * RANK(val)

    # 2. Path-Quality: Parkinson range volatility scaled by turnover to filter low-liquidity noise
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 40) # Increased smoothing window to dampen volatility noise
    
    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 60) # Increased decay to minimize churn

    # 4. Integrate microstructure and momentum with volume-weighted scaling
    # The factor prioritizes high-conviction, idiosyncratic price signals
    raw_signal = momentum - vwap_divergence
    
    # 5. Volatility adjustment: Normalize by volume-aware vol proxy
    scaled_signal = raw_signal / (np.sqrt(vol_proxy) + 1e-6)
    
    # 6. Quality Filter: Downweight illiquid names using share turnover to reduce slippage costs
    liq_filter = RANK(turnover)
    final_signal = scaled_signal * liq_filter

    # 7. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)