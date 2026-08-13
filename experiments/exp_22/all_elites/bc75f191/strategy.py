from __future__ import annotations
import pandas as pd
from helper import RANK, TS_RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume for microstructure signaling
    c = panel['close'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # Signal 1: Relative buying support (Low/Close). 
    # A low rank indicates the stock is currently trading near its recent low, 
    # which often signals mean-reversion strength.
    support_ratio = l / c
    support_rank = TS_RANK(support_ratio, 60)

    # Signal 2: Microstructure pressure (Close/VWAP deviation).
    # Prices deviating from VWAP represent short-term price pressure 
    # that typically mean-reverts within a liquid market structure.
    pressure = c / vwap
    pressure_rank = TS_RANK(pressure, 60)

    # Combine signals: We look for stocks with high support (low/close) 
    # and low pressure relative to VWAP.
    # Using rank summation to ensure cross-sectional stability.
    raw_signal = RANK(support_rank) - RANK(pressure_rank)

    # Apply DECAYLINEAR smoothing with a 40-bar horizon to reduce high-frequency 
    # turnover and improve the turnover-penalized fitness core.
    # This forces the signal to be more persistent over time, reducing costs.
    smoothed_factor = DECAYLINEAR(raw_signal, 40)

    # Final ranking for stable cross-sectional positioning.
    return RANK(smoothed_factor)