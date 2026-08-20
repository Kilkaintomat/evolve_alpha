from __future__ import annotations
import numpy as np
import pandas as pd
from helper import SHIFT, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and vwap for liquidity-based pressure signals
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    # Use brent as a macro-conditioning filter to differentiate the anomaly from pure momentum
    # We take a 60-day trend of the Brent oil price to tilt the portfolio towards macro-favorable regimes
    brent = panel['brent'].unstack('secid')
    brent_trend = brent / SHIFT(brent, 60) - 1.0
    # Microstructure pressure: identifying stocks that trade significantly away from their vwap
    # This signal captures liquidity-driven mean reversion
    factor_raw = (c / v - 1.0)
    # Aggregate with a 60-day moving average to stabilize the signal against daily noise
    # This reduces signal churn and improves the information horizon
    factor_smoothed = EMA(factor_raw, 60)
    # Combine the microstructure signal with the macro-trend tilt
    # The multiplication acts as a conditional filter: we prioritize the signal in line with oil trends
    final_factor = factor_smoothed * brent_trend
    # Return the factor, maintaining cross-sectional rank-ordering
    return final_factor