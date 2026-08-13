from __future__ import annotations
import pandas as pd
from helper import WMA_CN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant price and volume data for cross-sectional processing
    # Using VWAP and price to capture intraday microstructure divergence
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate liquidity-divergence metric: price vs VWAP normalized by daily range
    # This captures overreaction without being a pure momentum clone
    range_val = h - lo + 1e-12
    divergence = (c - vwap) / range_val
    
    # Apply WMA_CN to smooth the signal, reducing turnover and noise
    # This stabilizes the alpha and improves decay characteristics
    smoothed_factor = WMA_CN(divergence, 10)
    
    # Return the wide factor (begin x secid) for the harness
    return smoothed_factor