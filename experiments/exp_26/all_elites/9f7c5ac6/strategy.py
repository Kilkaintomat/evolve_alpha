from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, LOG, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract high and low prices to calculate microstructure proxy
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Corwin-Schultz spread estimator logic: Gamma is the square of the log high/low range
    # We use a 2-day rolling window to capture the daily spread component without excessive smoothing
    # This measures intraday volatility and liquidity frictions (microstructure noise)
    hl_ratio = LOG(h / l)**2
    
    # Calculate the moving average of the range to create a smoothed liquidity signal
    # Longer windows (20) provide stability while keeping it distinct from raw momentum
    spread_proxy = TS_MEAN(hl_ratio, 20)
    
    # Invert the signal: stocks with higher inferred spreads (higher spreads = more friction)
    # typically act as candidates for short-term risk premia or underperformance
    # Returning negative spread as the factor to rank.
    return -spread_proxy