from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract volume to identify liquidity-driven momentum shifts
    v = panel['volume'].unstack('secid')
    # Extract open and high to capture price movement dynamics
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    # Calculate price momentum relative to open
    price_mom = (h - o) / o.replace(0, 1)
    # Compute volume differential using decaylinear to prioritize recent activity while smoothing
    vol_diff = DECAYLINEAR(v - SHIFT(v, 1), 10)
    # Combine price momentum with volume differential to capture liquidity-validated price shifts
    raw_factor = price_mom * vol_diff
    # Apply ZSCORE to normalize the signal cross-sectionally for consistent ranking
    return ZSCORE(raw_factor)