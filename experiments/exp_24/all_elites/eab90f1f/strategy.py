from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to compute microstructure pressure
    # VWAP represents the average execution price, compared to close to see if volume was aggressive
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    # Calculate pressure: (Close - VWAP) / Close to normalize relative to price level
    pressure = (c - v) / c
    # Weigh pressure by volume to account for liquidity-heavy trades
    # Use a long lookback of 40 days and decay to create a persistent trend-following signal
    # The signal identifies sustained buying (or selling) pressure relative to the average execution price
    signal = DECAYLINEAR(pressure * vol, 40)
    # Return the rank to create a cross-sectional distribution for the long-only book
    return RANK(signal)