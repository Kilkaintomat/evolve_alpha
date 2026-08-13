from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate VWAP-relative price momentum to capture structural drift
    # Use 1e-12 as a stabilizer to prevent division errors
    vwap = panel['vwap'].unstack('secid')
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # Apply DECAYLINEAR over 90 bars to prioritize long-horizon stability
    # This reduces turnover and improves signal information decay
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Normalize using Parkinson-style range volatility (H/L) to handle regime shifts
    # This provides a more robust dampener than standard TS_STD
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # Beta-neuralization using 250-bar window for market-neutral stability
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # Return final cross-sectional rank for long-only book harness
    return RANK(residual_alpha)