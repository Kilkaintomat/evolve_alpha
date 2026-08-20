from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and vwap data for signal construction
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate volume-price divergence: (Price - VWAP) / VWAP
    # This captures the intensity of buying/selling pressure relative to the daily mean
    divergence = (c - vwap) / (vwap + 1e-9)
    
    # Weight the divergence by volume to identify institutional liquidity trends
    # and normalize by 20-bar trailing volatility to ensure consistent cross-sectional scale
    vol_std = TS_STD(divergence, 20)
    raw_signal = (divergence * vol) / (vol_std + 1e-9)
    
    # Apply 20-bar EMA to smooth idiosyncratic noise, reducing turnover and
    # increasing the information horizon for the beta-neutral book
    smoothed = EMA(raw_signal, 20)
    
    # Apply ZSCORE to normalize the distribution per bar, improving signal quality
    # for the constraint-based beta-neutral book projection
    return ZSCORE(smoothed)