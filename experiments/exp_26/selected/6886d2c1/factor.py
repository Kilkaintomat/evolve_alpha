from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume metrics
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    # Calculate microstructure signal: relative distance from volume-weighted average price
    # This captures short-term price pressure relative to active liquidity
    vwap_pressure = (c - v) / (v + 1e-9)
    # Normalize across the cross-section to focus on relative rankings
    z_pressure = ZSCORE(vwap_pressure)
    # Apply EMA to smooth the signal and reduce daily churn
    # Alpha 0.1 provides a decay consistent with a ~20-day horizon
    smoothed_factor = EMA(z_pressure, 20)
    # Rank the result to ensure tail-robust predictive ordering
    return RANK(smoothed_factor)