from __future__ import annotations
import pandas as pd
from helper import RANK, TS_RANK, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract key data series for input calculation
    # Unstacking converts panel to (begin x secid) for vector operations
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate raw ratio of low relative to close as a proxy for buying support
    # This captures the intraday relative strength of the stock within its price band
    ratio = lo / c
    
    # Convert raw ratio to a rolling percentile rank over 20 days
    # This mitigates extreme price moves and captures the cross-sectional relative strength
    ranked_ratio = TS_RANK(ratio, 20)
    
    # Normalize the ranking across the cross-section of liquid stocks
    # RANK ensures we focus on the relative ordering rather than absolute magnitudes
    factor = RANK(ranked_ratio)
    
    # Apply DECAYLINEAR smoothing to reduce high-frequency turnover
    # This forces the signal to be more persistent over time, reducing transaction costs
    smoothed_factor = DECAYLINEAR(factor, 10)
    
    # Return the finalized factor for rank-based position sizing
    return smoothed_factor