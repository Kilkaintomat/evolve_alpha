from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for microstructure-aware signal
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')

    # Calculate range-normalized position (Relative Strength Index variant)
    # Range provides a local context for price level (0 to 1)
    rng = (TS_MAX(high, 20) - TS_MIN(low, 20)).replace(0.0, np.nan)
    rel_pos = (close - TS_MIN(low, 20)) / rng

    # Use volume-weighted rank to ensure liquidity-sensitive signals
    # This forces the factor to emphasize liquid names within the cross-section
    volume_rank = RANK(volume)
    
    # Combine price position with volume interaction to capture flow alpha
    # Using EMA to smooth the signal, reducing turnover regularizer costs
    factor = EMA(rel_pos * volume_rank, 10)

    # Return the smoothed factor; NaN values naturally handle liquidity exclusions
    return factor