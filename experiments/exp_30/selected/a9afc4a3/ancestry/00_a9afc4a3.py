from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Decomposes price action into overnight (close_lagged to open) and intraday (open to close) components.
    Constructs an alpha based on the ratio of overnight performance to total daily volatility.
    Uses EMA for persistent, low-turnover signal estimation.
    """
    # Extract prices into wide format
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_lag = close.shift(1)
    
    # Overnight gap: (open - prev_close) / prev_close
    # Intraday move: (close - open) / open
    gap = (open_p - close_lag) / close_lag
    day_move = (close - open_p) / open_p
    
    # Define signal as the relative strength of the overnight gap against the intraday move.
    # Using EMA(20) to smooth the signal for lower turnover and higher consistency.
    # We add a small constant (1e-6) to denominator for stability.
    raw_signal = gap / (day_move.abs() + 1e-6)
    
    # Apply EMA smoothing to reduce signal churn (autocorrelation improvement).
    # Alpha=0.1 corresponds to a roughly 20-bar window for persistence.
    factor = EMA(raw_signal, 20)
    
    return factor