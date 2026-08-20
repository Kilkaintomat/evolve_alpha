from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required price and volume fields for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    prev_close = SHIFT(close, 1)
    vwap = panel['vwap'].unstack('secid')
    
    # Component 1: VWAP pressure represents liquidity demand/supply imbalance
    # Close below VWAP indicates selling pressure; above indicates buying pressure
    vwap_pressure = (close / vwap) - 1.0
    
    # Component 2: Overnight gap behavior
    # Captures the overnight return drift before market open
    overnight_gap = (open_price / prev_close) - 1.0
    
    # Combine signals with equal weight after Z-scoring each for robustness
    # Using ZSCORE ensures both signals contribute equally to the cross-sectional rank
    combined_signal = ZSCORE(vwap_pressure) + ZSCORE(overnight_gap)
    
    # Return the combined ranking factor
    return combined_signal