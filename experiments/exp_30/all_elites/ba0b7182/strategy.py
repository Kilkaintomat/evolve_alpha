from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Calculate overnight and intraday returns to capture distinct microstructure behavior
    # Overnight gap reversal is often mean-reverting
    prev_c = SHIFT(adj_c, 1)
    overnight_ret = (open_p - prev_c) / (prev_c + 1e-9)
    intraday_ret = (adj_c - open_p) / (open_p + 1e-9)
    
    # Combine returns with a slight preference for intraday momentum-reversal
    raw_signal = (0.2 * overnight_ret) + (0.8 * intraday_ret)
    
    # Scaling signal by liquidity (volume/value) to prioritize more robust price discovery
    # This helps filter out noise-dominated moves in low-liquidity bars
    liquidity_weight = volume / (value + 1e-6)
    weighted_signal = raw_signal * liquidity_weight
    
    # Apply 10-bar EMA to smooth noise without excessive persistence (lowering turnover impact)
    # 10 bars is significantly faster than the previous 60-bar window
    smoothed_signal = EMA(weighted_signal, 10)
    
    # Return ZSCORE to normalize cross-section for the long-only book
    return ZSCORE(smoothed_signal)