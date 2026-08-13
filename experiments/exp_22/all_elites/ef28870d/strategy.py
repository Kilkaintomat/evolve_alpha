from __future__ import annotations
import pandas as pd
from helper import ZSCORE, RANK


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate relative divergence of closing price from VWAP
    # This captures potential liquidity-driven mean reversion
    divergence = (c - v) / c
    
    # Normalize by the daily range (high-low) to prioritize signals where
    # the divergence is significant relative to current volatility
    # Use a small epsilon (1e-6) to prevent division by zero
    range_ = h - l
    signal = divergence / (range_ + 1e-6)
    
    # Return raw signal to be ranked cross-sectionally by the harness
    # Applying ZSCORE to dampen extreme outliers common in microstructure data
    return ZSCORE(signal)