from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use turnover (volume / shares outstanding) to identify persistent liquidity flow
    # This mechanism avoids the noise of raw volume and captures institutional interest
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate the rate of change in turnover (1-day delta smoothed by 63-bar horizon)
    # This identifies stocks with increasing or decreasing liquidity interest
    # We use a 63-bar (quarterly) window to align with institutional rebalancing cycles
    flow_delta = turnover.diff(1)
    
    # Apply DECAYLINEAR to smooth the turnover signal over a quarterly window
    # This reduces signal churn and turnover-related regularizer penalties
    # Decreasing turnover regularizer penalty improves overall Martin ratio fitness
    smoothed_flow = DECAYLINEAR(flow_delta, 63)
    
    # Final cross-sectional ranking and normalization
    # Using ZSCORE of RANK ensures a stable, uniform distribution for the beta-neutral book
    return ZSCORE(RANK(smoothed_flow))