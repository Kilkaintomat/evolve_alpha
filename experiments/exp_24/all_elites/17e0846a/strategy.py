from __future__ import annotations
import pandas as pd
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    # Close, high, low, vwap, market returns, and stock returns are extracted
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. VWAP-relative price drift to capture structural momentum
    # Provides a measure of price trend relative to execution volume
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Adaptive smoothing using 500-bar DECAYLINEAR
    # Longer window reduces churn, prioritizing trend stability over noise
    smoothed_signal = DECAYLINEAR(raw_signal, 500)
    
    # 3. Robust volatility normalization using 60-day EMA range volatility
    # Extending EMA lookback stabilizes the normalization factor against noise
    range_vol = EMA(h / (l + 1e-12), 60)
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # 4. Beta-neutralization with 250-bar window for market stability
    # Isolate idiosyncratic stock alpha from systemic market risk
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # 5. Cross-sectional ranking for long-only book harness
    # Final ranking for the book harness to drive performance
    return RANK(residual_alpha)