from __future__ import annotations
import pandas as pd
from helper import EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices to calculate Corwin-Schultz-style liquidity spread proxy
    # The ratio of high to low prices is a standard proxy for daily volatility and spread.
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    
    # Daily spread proxy: (High/Low) - 1. High volatility/spread often precedes reversal.
    # Using a daily range relative to price provides a normalized measure of microstructure friction.
    spread_proxy = (h / l) - 1
    
    # Apply EMA to enforce persistence and reduce the turnover regularizer penalty.
    # A 20-bar window provides a structural trend view rather than daily noise.
    # We use a negative sign because high spread proxies often correlate with future underperformance.
    factor = -1 * EMA(spread_proxy, 20)
    
    # Return the wide factor frame for the cross-sectional ranking.
    return factor