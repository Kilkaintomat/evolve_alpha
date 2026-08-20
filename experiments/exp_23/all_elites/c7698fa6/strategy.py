from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, REGBETA, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data for vectorization
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate Parkinson Range Volatility as a robust inverse-volatility multiplier
    # Parkinson range uses high/low to measure volatility, avoiding close-to-close noise
    parkinson_vol = (h / l).apply(lambda x: x.ewm(span=20).mean())
    
    # Measure microstructure pressure: price position within 20-day high-low range
    # This captures mean-reversion tendencies when price deviates from range boundaries
    range_denom = (TS_MAX(h, 20) - TS_MIN(l, 20))
    rpos = (c - TS_MIN(l, 20)) / (range_denom + 1e-9)
    
    # Normalize by volume and inverse Parkinson volatility
    # Favor liquid stocks where price moves are 'real' and not reflective of low-volatility noise
    alpha_raw = RANK(rpos) * RANK(v) / (parkinson_vol + 1e-6)
    
    # Beta-neutralization: remove market-linked returns using trailing 252-bar regression
    # This preserves only the idiosyncratic component of the signal
    beta = REGBETA(ret, mkt, 252)
    alpha_neutral = alpha_raw - (beta * mkt)
    
    # Apply heavy smoothing (60-day decay) to reduce churn and turnover penalty
    # This focuses the signal on persistent trends rather than high-frequency execution noise
    smoothed_alpha = DECAYLINEAR(alpha_neutral, 60)
    
    # Return final cross-sectional rank for stable long-only book construction
    return RANK(smoothed_alpha)