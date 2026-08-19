from __future__ import annotations
import pandas as pd
from helper import LOG, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate Corwin-Schultz microstructure volatility proxy
    # Log of (high/low)^2 captures the bid-ask spread and intraday volatility
    spread_proxy = (LOG(high / low)) ** 2
    
    # Normalize spread by relative turnover to identify abnormal microstructure noise
    # This conditions the reversal signal on liquidity, avoiding illiquid outliers
    # We add a small epsilon to denominator to prevent division by zero
    liquidity_adjusted_spread = spread_proxy / (turnover + 1e-9)
    
    # Apply a 60-bar DECAYLINEAR to smooth the signal and enforce persistence
    # This reduces signal churn (turnover) and improves the RankIC decay horizon
    smoothed_signal = DECAYLINEAR(liquidity_adjusted_spread, 60)
    
    # Return the negated smoothed signal to target reversal anomalies
    # Stocks with persistent high microstructure volatility tend to underperform
    # ZSCORE ensures a continuous cross-sectional ranking for the long-only book
    return -ZSCORE(smoothed_signal)