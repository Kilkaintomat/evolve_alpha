from __future__ import annotations
import pandas as pd
from helper import EMA, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate microstructure proxy
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Corwin-Schultz proxy: log of (high/low)^2 ratio captures volatility/spread
    # High values indicate wider spreads and potential for reversal
    spread_proxy = (LOG(high / low)) ** 2
    
    # Use EMA to dampen noise and enforce persistence, reducing churn
    # Alpha 0.1 corresponds to a roughly 20-bar window
    smoothed_spread = EMA(spread_proxy, 20)
    
    # Return the negated spread to capture the reversal effect
    # Stocks with recently high microstructure volatility tend to underperform
    return -smoothed_spread