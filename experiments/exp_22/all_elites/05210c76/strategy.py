from __future__ import annotations
import pandas as pd
from helper import SLOPE_T, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume data
    # Use adj_close to maintain consistency with dividend/split adjustments
    c = panel['adj_close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate 30-day price trend speed using SLOPE_T
    trend = SLOPE_T(c, 30)
    
    # Calculate relative volume (abnormal volume) to modulate conviction
    # Dividing by 60-day mean volume normalizes for varying liquidity per stock
    rel_vol = v / (TS_MEAN(v, 60) + 1e-6)
    
    # Modulate trend by relative volume
    # Stocks with high volume-backed price trends are prioritized
    conviction_trend = trend * rel_vol
    
    # Apply DECAYLINEAR to smooth the factor and improve signal persistence
    # A 20-bar horizon balances responsiveness with the need to reduce high-frequency churn
    return DECAYLINEAR(conviction_trend, 20)