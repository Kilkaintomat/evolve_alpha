from __future__ import annotations

import pandas as pd
import numpy as np

from helper import ZSCORE, DELTA, TS_MEAN, EMA, LOG


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    px = panel["adj_close"].unstack("secid")  # скорректированные цены
    vol = panel["volume"].unstack("secid")  # объёмы в штуках

    # Calculate On-Balance Volume (OBV) using actual price change magnitude
    # Using fillna(0.0) for volume to handle potential missing data gracefully
    obv = (DELTA(px, 1) * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a 10-day window for responsiveness
    # Normalize by the 10-day mean volume to account for liquidity differences
    # This addresses the 'slope_window' and 'normalization_window' rigidity
    slope_obv = DELTA(obv, 10) / (10.0 * TS_MEAN(vol, 10))

    # Calculate a momentum component using 42-day log returns, smoothed with an EMA
    # This introduces a 'new_mechanism_search' for price path quality
    log_ret_42d = LOG(px).diff(42)
    momentum_ema = EMA(log_ret_42d, 10) # Smooth the 42-day log return with a 10-day EMA

    # Z-score normalize each component to ensure equal weighting and handle outliers
    zscore_obv = ZSCORE(slope_obv)
    zscore_momentum = ZSCORE(momentum_ema)

    # Combine the Z-scored components into a single factor
    # Summing them allows both signals to contribute to the final ranking
    combined_factor = zscore_obv + zscore_momentum

    # Z-score normalize the combined factor to produce the final cross-sectional ranking
    # This standardizes the output and makes it comparable across time
    return ZSCORE(combined_factor)