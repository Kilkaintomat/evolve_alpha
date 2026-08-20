from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive series for vector operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    div = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Volume-weighted VWAP pressure
    # Capture institutional accumulation by weighting pressure by trade volume
    pressure = (c / vw - 1) * RANK(vol)
    
    # 2. Multi-horizon momentum blend: 5-day reversal and 60-day trend
    # Blend timescales to capture both microstructure mean-reversion and intermediate-term trend
    m5 = (c / SHIFT(c, 5) - 1)
    m60 = (c / SHIFT(c, 60) - 1)
    trend_signal = (RANK(m5) + RANK(m60)) / 2
    
    # 3. Macro-Structural Regime Gate: Liquidity-Volatility interaction
    # Use Parkinson range volatility and volume to define stable liquidity regimes
    parkinson_vol = (np.log(hi / lo) ** 2)
    regime_gate = RANK(vol) / (parkinson_vol.rolling(20).mean() + 1e-9)
    
    # 4. Dividend Yield integration to reduce style correlation with pure momentum
    # Adding fundamental yield helps drift away from crowded price-only momentum clusters
    yield_signal = RANK(div)
    
    # 5. Hybrid Alpha: Integrate microstructure, momentum, and regime-based filters
    raw_signal = (pressure * 0.3) + (trend_signal * 0.5) + (yield_signal * 0.2)
    conditioned_signal = raw_signal * regime_gate
    
    # 6. Smoothing: 60-bar DECAYLINEAR to balance responsiveness and low turnover
    # Reduced from 90 to 60 to soften extreme rank autocorrelation while keeping signal turnover low
    smoothed = DECAYLINEAR(conditioned_signal, 60)
    
    # 7. Final cross-sectional normalization for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))