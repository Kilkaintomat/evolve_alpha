from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Capture overnight liquidity anomaly (gap) and intraday reversal (open to close)
    # Overnight gap reversal: high overnight gaps often revert in the first bar
    overnight_ret = (open_p / SHIFT(close, 1)) - 1
    # Intraday reversal: open to close movement mean reversion
    intraday_ret = (close / open_p) - 1
    
    # Combine into raw reversal signal; negative sign indicates mean reversion
    reversal_signal = -(overnight_ret + intraday_ret)
    
    # Calculate volume-price interaction: prioritize reversal in high-volume events
    # This acts as a liquidity filter to ensure signal is supported by trading activity
    vol_norm = volume / volume.rolling(60).median()
    conditioned_signal = reversal_signal * vol_norm
    
    # Smooth with 15-bar window to reduce noise while maintaining recency
    # 15-bar decay is chosen to balance information decay and execution costs
    smoothed_signal = DECAYLINEAR(conditioned_signal, 15)
    
    # Final cross-sectional ZSCORE to stabilize relative ranking for the long-only book
    return ZSCORE(smoothed_signal)