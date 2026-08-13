from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # Component 1: 7-day mean-reversion, captures short-term price fluctuations
    # Using SCALE to maintain cross-sectional consistency
    rev = SCALE(TS_SUM(c, 7) / 7 - c)
    
    # Component 2: Microstructure pressure, VWAP vs Close deviation
    # Using ZSCORE to normalize the impact of price-volume divergence
    # Applying DECAYLINEAR for temporal stability (20-day window)
    vwap_dev = ZSCORE(DECAYLINEAR(c / vw - 1, 20))
    
    # Combined signal strategy: blend mean-reversion with microstructure pressure
    # Weighting tuned to favor signal persistence over erratic correlations
    return rev + 1.5 * vwap_dev