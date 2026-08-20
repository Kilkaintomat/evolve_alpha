from __future__ import annotations
import pandas as pd
from helper import IMAX, TS_STD, EMA, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack into wide format for cross-sectional operations
    high = panel['high'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    close = panel['close'].unstack('secid')
    
    # Calculate relative volume to filter for liquidity-validated moves
    rel_volume = (vol / vol.rolling(60).mean())
    
    # Calculate volatility to normalize the recency signal (volatility-adjustment)
    vol_adj = 1.0 / (TS_STD(high, 30) + 1e-12)
    
    # IMAX(30) calculates the recency of the high; normalized to [0, 1]
    recency_signal = IMAX(high, 30) / 30.0
    
    # Combine: Recency * Volatility_Adjustment * Relative_Volume
    # This ensures high-price recency is weighted by trend-regime and trade validation
    raw_signal = recency_signal * vol_adj * rel_volume
    
    # Rank cross-sectionally to standardize outcomes across the universe
    ranked_signal = RANK(raw_signal)
    
    # Apply EMA smoothing to reduce turnover and increase signal stability
    # This balances the high churn of the base mechanism with the turnover cost constraint
    smoothed_signal = EMA(ranked_signal, span=5)
    
    return smoothed_signal