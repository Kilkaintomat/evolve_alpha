from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary price and volume fields for microstructure analysis
    # Using adj_close for return-based metrics, vwap for liquidity pressure
    c = panel['adj_close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')

    # Calculate VWAP deviation: (Price / VWAP) - 1
    # This captures short-term price pressure relative to liquidity provided
    vwap_pressure = (c / vwap.replace(0, float('nan'))) - 1

    # Smooth the pressure signal over a 20-day window to reduce noise and turnover
    # DECAYLINEAR gives more weight to recent observations while providing stability
    smoothed_alpha = DECAYLINEAR(vwap_pressure, 20)

    # Cross-sectional ranking to produce the alpha factor
    # Applying ZSCORE after ranking enhances tail separation
    final_factor = ZSCORE(RANK(smoothed_alpha))

    return final_factor