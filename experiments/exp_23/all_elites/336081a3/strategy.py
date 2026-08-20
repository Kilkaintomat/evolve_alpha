from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interplay
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    # Calculate microstructure pressure proxy: deviation of price from VWAP
    # This captures short-term accumulation/distribution patterns
    price_pressure = (close / vwap) - 1.0
    # Normalize by turnover to focus on liquidity-stable names where price impact is informative
    # Using ZSCORE here ensures the signal is cross-sectionally aligned
    raw_signal = ZSCORE(price_pressure) * ZSCORE(turnover)
    # Apply decay-linear smoothing to increase rank-autocorrelation and reduce turnover
    # The goal is to reach autocorrelation > 0.9 to lower the turnover penalty
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    # Return the ranked cross-sectional factor
    return RANK(smoothed_signal)