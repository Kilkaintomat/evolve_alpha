from __future__ import annotations
import pandas as pd
from helper import SHIFT, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw daily price/volume data
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Normalize volume by rolling 60-day median to control for structural market liquidity
    v_norm = v / v.rolling(60).median()
    
    # Price range for normalization
    price_range = (h - l).replace(0, 1e-9)
    
    # Intraday pressure proxy: VWAP vs Range Midpoint
    # Deviation of VWAP from the midpoint captures latent liquidity demand
    midpoint = (h + l) / 2
    pressure = (vwap - midpoint) / price_range
    
    # Combined signal: Interaction of price range divergence and pressure
    # We preserve the range-divergence logic as it was a stable parent mechanism
    divergence = ((h + l) / 2 - (SHIFT(h, 1) + SHIFT(l, 1)) / 2) / price_range
    raw_signal = divergence * pressure / v_norm
    
    # Volatility scaling over 20 days to normalize returns for risk-adjusted ranking
    vol = TS_STD(panel['ret'].unstack('secid'), 20)
    scaled_signal = raw_signal / (vol + 1e-9)
    
    # Apply DECAYLINEAR with a 45-day window to reduce noise and maintain autocorrelation > 0.9
    # This balances the signal's responsiveness with execution cost constraints
    return DECAYLINEAR(scaled_signal, 45)