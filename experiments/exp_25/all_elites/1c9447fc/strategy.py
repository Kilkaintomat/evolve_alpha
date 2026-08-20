from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking the required price and volume fields to wide format
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate price deviation from VWAP as a signal of intraday pressure
    # A positive deviation suggests exhaustion or overextension, negative suggests accumulation
    price_pressure = (close / vwap) - 1.0

    # Normalize the pressure signal using a rolling window to account for liquidity differences
    # We use turnover as a conditioning factor to weight the signal by market interest
    smoothed_turnover = DECAYLINEAR(turnover, 20)
    signal = price_pressure * smoothed_turnover

    # Apply cross-sectional ranking to produce the final alpha factor
    # Ranking ensures the signal is beta-neutralized in the cross-section and robust to scale
    return RANK(signal)