from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, REGBETA, ZSCORE, TS_MAX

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
    # Increased smoothing from 40 to 80 to dampen volatility noise and reduce churn
    parkinson = (np.log(np.maximum(high / low, 1.0001))**2)
    vol_proxy = DECAYLINEAR(parkinson, 80)
    
    # 3. Residual Momentum: Isolate idiosyncratic component using 60-day beta
    # Increased decay from 60 to 120 to minimize signal churn and improve rank autocorrelation
    beta = REGBETA(ret, mkt, 60)
    resid_ret = ret - (beta.shift(1) * mkt)
    momentum = DECAYLINEAR(resid_ret, 120)

    # 4. Integrate microstructure and momentum with volume-weighted scaling
    raw_signal = momentum - vwap_divergence
    
    # 5. Drawdown-Aware Scaling: Penalize high-drawdown names to stabilize performance
    # Scaling by distance from 252-day peak reduces exposure to falling knives
    peak = TS_MAX(close, 252)
    drawdown_penalty = (close / (peak + 1e-6))
    
    # 6. Normalize by volume-aware vol proxy and apply drawdown penalty
    scaled_signal = (raw_signal * drawdown_penalty) / (np.sqrt(vol_proxy) + 1e-6)
    
    # 7. Quality Filter: Downweight illiquid names using share turnover to reduce slippage costs
    liq_filter = RANK(turnover)
    final_signal = scaled_signal * liq_filter

    # 8. Final cross-sectional normalization consistent with book constraints
    return ZSCORE(final_signal)