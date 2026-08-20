from __future__ import annotations
import pandas as pd
from helper import IMAX, IMIN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract structural price components to calculate range-based signal
    h = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    # Use close vs vwap to capture intraday price pressure/liquidity exhaustion
    c = panel["close"].unstack("secid")
    vwap = panel["vwap"].unstack("secid")
    # Calculate 30-day range oscillator
    range_osc = (IMAX(h, 30) - IMIN(lo, 30))
    # Intraday pressure signal: deviation of close from vwap relative to price
    intraday_pressure = (c - vwap) / c
    # Combine signals: range oscillator provides the trend component, 
    # pressure signal adds microstructure context. Apply EMA to stabilize.
    combined_signal = EMA(range_osc * intraday_pressure, 20)
    return combined_signal